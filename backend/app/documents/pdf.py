from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader

from app.documents.errors import ExtractionFailed, InvalidDocument, UnsupportedDocument


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


@dataclass(frozen=True)
class PdfExtraction:
    pages: tuple[ExtractedPage, ...]
    status: str


class PdfTextExtractor:
    def __init__(self, *, max_bytes: int = 20_000_000, max_pages: int = 250):
        self.max_bytes = max_bytes
        self.max_pages = max_pages

    def extract(self, content: bytes) -> PdfExtraction:
        if not content or len(content) > self.max_bytes:
            raise InvalidDocument("PDF is empty or exceeds the configured byte limit")
        if not content.startswith(b"%PDF-"):
            raise InvalidDocument("Input does not have a PDF header")
        try:
            reader = PdfReader(BytesIO(content), strict=True)
            if reader.is_encrypted:
                raise UnsupportedDocument("Encrypted PDFs are not supported")
            if len(reader.pages) == 0:
                raise InvalidDocument("PDF contains no pages")
            if len(reader.pages) > self.max_pages:
                raise UnsupportedDocument("PDF exceeds the configured page limit")
            pages = []
            for index, page in enumerate(reader.pages, start=1):
                try:
                    text = page.extract_text(extraction_mode="plain") or ""
                except Exception as exc:
                    raise ExtractionFailed(f"Text extraction failed on page {index}") from exc
                pages.append(ExtractedPage(page_number=index, text=text.strip()))
        except (InvalidDocument, UnsupportedDocument, ExtractionFailed):
            raise
        except Exception as exc:
            raise InvalidDocument("PDF is malformed, truncated or unsupported") from exc
        status = "SUCCEEDED" if any(page.text for page in pages) else "LOW_CONFIDENCE"
        return PdfExtraction(pages=tuple(pages), status=status)
