"""Analyst-uploaded sources and reproducible, text-only fragment locations."""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from sqlalchemy.orm import Session

from app.config import settings
from app.documents.errors import DocumentNotFound, InvalidDocument, UnsupportedDocument
from app.documents.pdf import PdfTextExtractor
from app.documents.service import VersionedDocuments
from app.documents.storage import LocalFileStorageProvider, StoragePort

SourceFormat = Literal["pdf", "txt", "vtt"]
_UPLOAD_PREFIX = "upload:"
_MAX_FRAGMENT_CHARS = 4_000
_MAX_TEXT_FRAGMENTS = 5_000
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_TIMESTAMP = r"(?:(?:[0-9]{2,}):)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}"
_TIMING = re.compile(rf"({_TIMESTAMP})[ \t]+-->[ \t]+({_TIMESTAMP})(?:[ \t]+.*)?")


@dataclass(frozen=True)
class SourceFragment:
    text: str
    location: str


@dataclass(frozen=True)
class UploadedExtraction:
    fragments: tuple[SourceFragment, ...]
    status: str = "SUCCEEDED"


def source_format(filename: str) -> SourceFormat:
    if (not filename or len(filename) > 255 or filename != filename.strip()
            or not filename.isprintable() or "/" in filename or "\\" in filename):
        raise InvalidDocument("Invalid upload filename")
    extension = Path(filename).suffix.lower()[1:]
    if extension not in {"pdf", "txt", "vtt"}:
        raise UnsupportedDocument("Choose a PDF, TXT or VTT file")
    return cast(SourceFormat, extension)


def upload_key(filename: str, workflow_id: str | None) -> str:
    if workflow_id is None:
        return _UPLOAD_PREFIX + filename
    return f"trial-upload:{workflow_id}:{filename}"


def _text_fragments(text: str):
    offset, line = 0, 1
    while offset < len(text):
        end = min(offset + _MAX_FRAGMENT_CHARS, len(text))
        if end < len(text) and (line_break := text.rfind("\n", offset, end)) >= offset:
            end = line_break + 1
        segment = text[offset:end]
        newlines = segment.count("\n")
        last_line = line + newlines - int(segment.endswith("\n"))
        if segment.strip():
            location = f"Wiersz {line}" if line == last_line else f"Wiersze {line}–{last_line}"
            yield SourceFragment(segment.strip(), location)
        offset, line = end, line + newlines


def _timestamp_ms(timestamp: str) -> int:
    clock, millis = timestamp.split(".")
    total = 0
    for part in clock.split(":"):
        total = total * 60 + int(part)
    return total * 1000 + int(millis)


def _vtt_fragments(text: str):
    header, *blocks = re.split(r"\n(?:[ \t]*\n)+", text.strip("\n"))
    if not re.fullmatch(r"WEBVTT(?:[ \t].*)?", header.split("\n", 1)[0]) or "-->" in header:
        raise InvalidDocument("Invalid WebVTT header")
    previous_start = 0
    for block in blocks:
        lines = block.split("\n")
        first = lines[0].strip()
        if first in {"STYLE", "REGION", "NOTE"} or first.startswith(("NOTE ", "NOTE\t")):
            continue
        index = 0 if "-->" in first else 1
        timing = _TIMING.fullmatch(lines[index].strip()) if len(lines) > index + 1 else None
        if timing is None:
            raise InvalidDocument("Invalid WebVTT cue")
        start, end = timing.groups()
        if any(len(value) > 15 for value in (start, end)):
            raise InvalidDocument("WebVTT cue time is out of range")
        start_ms = _timestamp_ms(start)
        if start_ms < previous_start or _timestamp_ms(end) <= start_ms:
            raise InvalidDocument("Invalid WebVTT cue timing")
        previous_start = start_ms
        content = "\n".join(lines[index + 1:]).strip()
        for offset in range(0, len(content), _MAX_FRAGMENT_CHARS):
            yield SourceFragment(content[offset:offset + _MAX_FRAGMENT_CHARS], f"{start} – {end}")


class UploadedDocuments(VersionedDocuments):
    def __init__(self, session: Session, storage: StoragePort, pdf: PdfTextExtractor):
        super().__init__(session, storage)
        self.pdf = pdf

    @classmethod
    def from_config(cls, session: Session):
        return cls(session, LocalFileStorageProvider(Path(settings.document_storage_dir)),
                   PdfTextExtractor(max_bytes=settings.document_max_bytes,
                                    max_pages=settings.document_max_pages))

    def extract(self, format: SourceFormat, content: bytes) -> UploadedExtraction:
        if not content or len(content) > self.pdf.max_bytes:
            raise InvalidDocument("File is empty or exceeds the configured byte limit")
        if format == "pdf":
            result = self.pdf.extract(content)
            return UploadedExtraction(tuple(
                SourceFragment(page.text, f"Strona {page.page_number}") for page in result.pages
            ), result.status)
        try:
            text = content.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError as exc:
            raise InvalidDocument("TXT and VTT must use UTF-8 encoding") from exc
        if not text.strip() or _CONTROL.search(text):
            raise InvalidDocument("File has no readable text or contains control characters")
        fragments = []
        for fragment in (_text_fragments(text) if format == "txt" else _vtt_fragments(text)):
            if len(fragments) >= _MAX_TEXT_FRAGMENTS:
                raise UnsupportedDocument("File exceeds the text fragment limit")
            fragments.append(fragment)
        if not fragments:
            raise InvalidDocument("File does not contain any readable fragments")
        return UploadedExtraction(tuple(fragments))

    def upload(
        self, project_id: str, filename: str, content: bytes, *, workflow_id: str | None = None,
    ):
        format = source_format(filename)
        result = self.extract(format, content)
        return self.record_version(
            project_id, upload_key(filename, workflow_id), filename, content,
            len(result.fragments), result.status,
        )

    def read_version(
        self, project_id: str, document_id: str, version_id: str, *, workflow_id: str | None = None,
    ):
        document = self.repository.get_document(document_id)
        version = self.repository.get_version(version_id)
        # Older evidence links still refer to exact versions of project-level uploads.
        if (document is None or document.project_id != project_id
                or document.source_key not in {
                    upload_key(document.filename, workflow_id), upload_key(document.filename, None),
                }
                or version is None or version.document_id != document_id):
            raise DocumentNotFound("Source version does not resolve within this project")
        content = self.storage.get(version.binary_ref, version.checksum_sha256)
        return document, version, self.extract(source_format(document.filename), content)

    def resolve_fragment(
        self, project_id: str, document_id: str, version_id: str, number: int,
        *, workflow_id: str | None = None,
    ):
        _, version, result = self.read_version(
            project_id, document_id, version_id, workflow_id=workflow_id,
        )
        if not 1 <= number <= len(result.fragments):
            raise DocumentNotFound("Source fragment does not resolve within this project")
        return result.fragments[number - 1], version
