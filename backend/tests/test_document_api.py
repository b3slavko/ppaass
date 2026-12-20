import json
from io import BytesIO

import pytest
from app.documents.api import get_session
from app.documents.models import DocumentBase
from app.main import app
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session

client = TestClient(app)
HEADERS = {"X-Analyst-ID": "analyst-local", "X-Project-ID": "project-local"}


def make_pdf(text: str = "Synthetic evidence") -> bytes:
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
def document_api(tmp_path, monkeypatch):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "manifest.json").write_text(
        json.dumps({"files": ["approved.pdf"]}), encoding="utf-8"
    )
    (corpus / "approved.pdf").write_bytes(make_pdf())
    monkeypatch.setenv("PPAASS_PDF_CORPUS_DIR", str(corpus))
    monkeypatch.setenv("PPAASS_DOCUMENT_STORAGE_DIR", str(tmp_path / "storage"))

    from app.config import settings

    monkeypatch.setattr(settings, "pdf_corpus_dir", str(corpus))
    monkeypatch.setattr(settings, "document_storage_dir", str(tmp_path / "storage"))

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    DocumentBase.metadata.create_all(engine)

    def override_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    yield
    app.dependency_overrides.pop(get_session, None)
    engine.dispose()


def test_ingest_and_resolve_approved_pdf_page(document_api):
    ingested = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        headers=HEADERS,
        json={"filename": "approved.pdf"},
    )
    assert ingested.status_code == 200
    payload = ingested.json()
    assert payload["project_id"] == "project-local"
    assert payload["page_count"] == 1
    assert payload["evidence_refs"][0]["page_number"] == 1

    resolved = client.get(
        f"/api/v1/projects/project-local/documents/{payload['document_id']}"
        f"/versions/{payload['version_id']}/pages/1",
        headers=HEADERS,
    )
    assert resolved.status_code == 200
    assert resolved.json()["trust"] == "UNTRUSTED_EVIDENCE"
    assert "Synthetic evidence" in resolved.json()["text"]
    assert resolved.json()["checksum_sha256"] == payload["checksum_sha256"]


def test_ingest_is_idempotent_for_same_project_and_pdf(document_api):
    url = "/api/v1/projects/project-local/documents/ingest"
    first = client.post(url, headers=HEADERS, json={"filename": "approved.pdf"})
    second = client.post(url, headers=HEADERS, json={"filename": "approved.pdf"})
    assert first.status_code == second.status_code == 200
    assert first.json()["document_id"] == second.json()["document_id"]
    assert first.json()["version_id"] == second.json()["version_id"]
    assert second.json()["idempotent"] is True


def test_ingest_rejects_files_not_in_approved_manifest(document_api):
    response = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        headers=HEADERS,
        json={"filename": "../secret.pdf"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "INVALID_DOCUMENT"


def test_document_api_enforces_project_scope(document_api):
    response = client.post(
        "/api/v1/projects/other-project/documents/ingest",
        headers=HEADERS,
        json={"filename": "approved.pdf"},
    )
    assert response.status_code == 403


def test_document_api_requires_analyst_context(document_api):
    response = client.post(
        "/api/v1/projects/project-local/documents/ingest",
        json={"filename": "approved.pdf"},
    )
    assert response.status_code == 401


def test_document_api_openapi_declares_ingestion_contract():
    schema = app.openapi()
    operation = schema["paths"][
        "/api/v1/projects/{project_id}/documents/ingest"
    ]["post"]
    assert operation["requestBody"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("/IngestCorpusDocumentRequest")
