import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.documents.errors import DocumentConflict, DocumentNotFound, InvalidDocument
from app.documents.models import DocumentVersionRecord
from app.documents.pdf import PdfTextExtractor
from app.documents.repository import SqlAlchemyDocumentRepository
from app.documents.storage import LocalFileStorageProvider, StoragePort

_SAFE_FILENAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]{0,200}\.pdf$", re.IGNORECASE)


@dataclass(frozen=True)
class EvidenceReference:
    document_id: str
    version_id: str
    checksum_sha256: str
    page_number: int
    excerpt: str


@dataclass(frozen=True)
class ResolvedEvidence:
    reference: EvidenceReference
    text: str
    filename: str | None = None
    version_number: int | None = None


@dataclass(frozen=True)
class IngestionResult:
    document_id: str
    version_id: str
    version_number: int
    checksum_sha256: str
    page_count: int
    extraction_status: str
    evidence: tuple[EvidenceReference, ...]
    idempotent: bool


class VersionedDocuments:
    def __init__(self, session: Session, storage: StoragePort):
        self.session = session
        self.repository = SqlAlchemyDocumentRepository(session)
        self.storage = storage

    def record_version(
        self, project_id: str, source_key: str, filename: str, content: bytes,
        count: int, extraction_status: str,
    ) -> tuple[DocumentVersionRecord, bool]:
        checksum = hashlib.sha256(content).hexdigest()
        # A concurrent first import can win the source key between lookup and insert.
        for _ in range(2):
            try:
                document = self.repository.get_by_source(project_id, source_key)
                if document is None:
                    document = self.repository.create_document(project_id, source_key, filename)
                versions = self.repository.list_versions(document.id)
                existing = next((v for v in versions if v.checksum_sha256 == checksum), None)
                if existing:
                    return existing, True

                version_id = str(uuid4())
                binary_ref = hashlib.sha256(f"{document.id}:{version_id}".encode()).hexdigest()
                version = self.repository.create_version(
                    id=version_id, document_id=document.id, version_number=len(versions) + 1,
                    checksum_sha256=checksum, byte_length=len(content), binary_ref=binary_ref,
                    page_count=count, extraction_status=extraction_status,
                )
            except IntegrityError:
                self.session.rollback()
                continue
            self.storage.put(binary_ref, content, checksum)
            self.session.commit()
            return version, False
        raise DocumentConflict("The document changed during import; retry the upload.")


class PdfDocumentService(VersionedDocuments):
    def __init__(
        self,
        session: Session,
        storage: StoragePort,
        corpus_root: Path,
        approved_filenames: set[str],
        extractor: PdfTextExtractor | None = None,
    ):
        super().__init__(session, storage)
        self.corpus_root = corpus_root.expanduser().resolve()
        self.approved_filenames = frozenset(approved_filenames)
        self.extractor = extractor or PdfTextExtractor()

    @classmethod
    def from_config(cls, session: Session) -> "PdfDocumentService":
        from app.config import settings

        corpus_root = Path(settings.pdf_corpus_dir).expanduser().resolve()
        manifest_path = corpus_root / "manifest.json"
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise InvalidDocument("Approved PDF corpus manifest is missing or unsafe")
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            filenames = manifest["files"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise InvalidDocument("Approved PDF corpus manifest is invalid") from exc
        if not isinstance(filenames, list) or not all(
            isinstance(name, str) and _SAFE_FILENAME.fullmatch(name) for name in filenames
        ):
            raise InvalidDocument("Approved PDF corpus manifest contains invalid filenames")
        return cls(
            session=session,
            storage=LocalFileStorageProvider(Path(settings.document_storage_dir)),
            corpus_root=corpus_root,
            approved_filenames=set(filenames),
            extractor=PdfTextExtractor(
                max_bytes=settings.document_max_bytes,
                max_pages=settings.document_max_pages,
            ),
        )

    def ingest_corpus_file(self, project_id: str, filename: str) -> IngestionResult:
        if not project_id or len(project_id) > 128:
            raise InvalidDocument("A valid project scope is required")
        if (
            not _SAFE_FILENAME.fullmatch(filename)
            or Path(filename).name != filename
            or filename not in self.approved_filenames
        ):
            raise InvalidDocument("PDF filename is not in the approved corpus manifest")
        unresolved_source = self.corpus_root / filename
        if unresolved_source.is_symlink():
            raise InvalidDocument("Symbolic links are not accepted in the corpus")
        source = unresolved_source.resolve()
        if not source.is_relative_to(self.corpus_root):
            raise InvalidDocument("Corpus path escapes the configured root")
        try:
            if source.stat().st_size > self.extractor.max_bytes:
                raise InvalidDocument("PDF exceeds the configured byte limit")
            content = source.read_bytes()
        except FileNotFoundError as exc:
            raise DocumentNotFound("PDF is not present in the configured corpus") from exc
        except OSError as exc:
            raise InvalidDocument("Unable to read PDF from configured corpus") from exc
        return self._ingest(project_id, filename, content)

    def _ingest(self, project_id: str, filename: str, content: bytes) -> IngestionResult:
        extraction = self.extractor.extract(content)
        version, idempotent = self.record_version(
            project_id, filename, filename, content, len(extraction.pages), extraction.status,
        )
        evidence = self._evidence(version.document_id, version.id,
                                  version.checksum_sha256, extraction.pages)
        return IngestionResult(
            version.document_id, version.id, version.version_number, version.checksum_sha256,
            version.page_count, version.extraction_status, evidence, idempotent,
        )

    @staticmethod
    def _evidence(document_id: str, version_id: str, checksum: str, pages):
        return tuple(
            EvidenceReference(document_id, version_id, checksum, page.page_number, page.text)
            for page in pages if page.text
        )

    def resolve_page(
        self, project_id: str, document_id: str, version_id: str, page_number: int,
        *, require_approved: bool = False,
    ) -> ResolvedEvidence:
        document = self.repository.get_document(document_id)
        version = self.repository.get_version(version_id)
        if (
            document is None
            or document.project_id != project_id
            or document.source_key != document.filename
            or (require_approved and document.filename not in self.approved_filenames)
            or version is None
            or version.document_id != document_id
            or page_number < 1
            or page_number > version.page_count
        ):
            raise DocumentNotFound("Document page does not resolve within this project")
        content = self.storage.get(version.binary_ref, version.checksum_sha256)
        extraction = self.extractor.extract(content)
        page = extraction.pages[page_number - 1]
        reference = EvidenceReference(
            document_id=document_id,
            version_id=version_id,
            checksum_sha256=version.checksum_sha256,
            page_number=page_number,
            excerpt=page.text,
        )
        return ResolvedEvidence(reference=reference, text=page.text, filename=document.filename,
                                version_number=version.version_number)

    def resolve_evidence(self, project_id: str, reference: EvidenceReference) -> ResolvedEvidence:
        document = self.repository.get_document(reference.document_id)
        version = self.repository.get_version(reference.version_id)
        if (
            document is None
            or document.project_id != project_id
            or document.source_key != document.filename
            or version is None
            or version.document_id != reference.document_id
            or version.checksum_sha256 != reference.checksum_sha256
            or reference.page_number < 1
            or reference.page_number > version.page_count
        ):
            raise DocumentNotFound("Evidence reference does not resolve within this project")
        content = self.storage.get(version.binary_ref, version.checksum_sha256)
        extraction = self.extractor.extract(content)
        page = extraction.pages[reference.page_number - 1]
        if page.text != reference.excerpt:
            raise DocumentNotFound("Evidence excerpt no longer matches its immutable source page")
        return ResolvedEvidence(reference=reference, text=page.text, filename=document.filename,
                                version_number=version.version_number)
