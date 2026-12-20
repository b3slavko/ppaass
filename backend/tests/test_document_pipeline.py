import hashlib
from io import BytesIO

import pytest

from app.documents.errors import (
    DocumentNotFound,
    IntegrityFailure,
    InvalidDocument,
    StorageFailure,
    UnsupportedDocument,
)
from app.documents.models import DocumentBase
from app.documents.pdf import PdfTextExtractor
from app.documents.service import PdfDocumentService
from app.documents.storage import LocalFileStorageProvider
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def make_pdf(text: str = "Process evidence") -> bytes:
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    DocumentBase.metadata.create_all(engine)
    with Session(engine) as db:
        yield db


def test_extracts_text_with_page_number():
    result = PdfTextExtractor().extract(make_pdf("Hello evidence"))
    assert result.status == "SUCCEEDED"
    assert result.pages[0].page_number == 1
    assert "Hello evidence" in result.pages[0].text


def test_invalid_and_truncated_pdf_are_explicit():
    with pytest.raises(InvalidDocument):
        PdfTextExtractor().extract(b"not a pdf")
    with pytest.raises(InvalidDocument):
        PdfTextExtractor().extract(b"%PDF-1.4\ntruncated")


def test_encrypted_pdf_is_explicitly_unsupported():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("secret")
    buffer = BytesIO()
    writer.write(buffer)
    with pytest.raises(UnsupportedDocument):
        PdfTextExtractor().extract(buffer.getvalue())


def test_blank_or_scanned_pdf_is_low_confidence_not_success():
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    buffer = BytesIO()
    writer.write(buffer)
    assert PdfTextExtractor().extract(buffer.getvalue()).status == "LOW_CONFIDENCE"


def test_storage_round_trip_and_checksum_mismatch(tmp_path):
    storage = LocalFileStorageProvider(tmp_path / "storage")
    payload = b"synthetic pdf bytes"
    checksum = hashlib.sha256(payload).hexdigest()
    ref = hashlib.sha256(b"opaque-ref").hexdigest()
    storage.put(ref, payload, checksum)
    assert storage.get(ref, checksum) == payload
    with pytest.raises(IntegrityFailure):
        storage.put(hashlib.sha256(b"other-ref").hexdigest(), payload, "0" * 64)
    with pytest.raises(IntegrityFailure):
        storage.get(ref, "0" * 64)


def test_storage_rejects_path_traversal(tmp_path):
    storage = LocalFileStorageProvider(tmp_path / "storage")
    with pytest.raises(StorageFailure):
        storage.get("../outside", "0" * 64)


def test_ingestion_is_idempotent_and_versions_changed_content(session, tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    source = corpus / "process.pdf"
    source.write_bytes(make_pdf("Version one"))
    service = PdfDocumentService(
        session, LocalFileStorageProvider(tmp_path / "store"), corpus, {"process.pdf"}
    )
    first = service.ingest_corpus_file("project-1", "process.pdf")
    again = service.ingest_corpus_file("project-1", "process.pdf")
    assert first.document_id == again.document_id
    assert first.version_id == again.version_id
    assert again.idempotent is True
    assert first.evidence[0].page_number == 1
    assert first.evidence[0].version_id == first.version_id
    assert "Version one" in service.resolve_evidence("project-1", first.evidence[0]).text
    with pytest.raises(DocumentNotFound):
        service.resolve_evidence("other-project", first.evidence[0])
    source.write_bytes(make_pdf("Version two"))
    second = service.ingest_corpus_file("project-1", "process.pdf")
    assert second.document_id == first.document_id
    assert second.version_number == 2
    assert second.version_id != first.version_id
    assert second.checksum_sha256 != first.checksum_sha256
    stored_version = service.repository.get_version(first.version_id)
    stored_version.page_count = 99
    with pytest.raises(ValueError, match="immutable"):
        session.commit()
    session.rollback()


def test_corpus_import_rejects_traversal_and_symlinks(session, tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    outside = tmp_path / "outside.pdf"
    outside.write_bytes(make_pdf())
    (corpus / "link.pdf").symlink_to(outside)
    service = PdfDocumentService(
        session, LocalFileStorageProvider(tmp_path / "store"), corpus, {"process.pdf", "link.pdf"}
    )
    with pytest.raises(InvalidDocument):
        service.ingest_corpus_file("project-1", "../outside.pdf")
    with pytest.raises(InvalidDocument):
        service.ingest_corpus_file("project-1", "outside.pdf")
    with pytest.raises(InvalidDocument):
        service.ingest_corpus_file("project-1", "link.pdf")
