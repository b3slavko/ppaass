from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.auth.context import (
    LocalProjectMembershipResolver,
    RequestContext,
    ResourceScopeGuard,
)
from app.config import settings
from app.documents.errors import (
    DocumentNotFound,
    DocumentPipelineError,
    InvalidDocument,
    UnsupportedDocument,
)
from app.documents.repository import SqlAlchemyDocumentRepository
from app.documents.service import PdfDocumentService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/documents",
    tags=["documents"],
)
_engine = create_engine(settings.database_url, pool_pre_ping=True)
_Session = sessionmaker(bind=_engine, expire_on_commit=False)
_membership = LocalProjectMembershipResolver(settings)
_scope = ResourceScopeGuard()


class IngestCorpusDocumentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(min_length=1, max_length=255)


def get_session():
    with _Session() as session:
        yield session


def get_context(
    project_id: str,
    x_analyst_id: str | None = Header(default=None),
    x_project_id: str | None = Header(default=None),
    x_correlation_id: str | None = Header(default=None),
) -> RequestContext:
    context = _membership.resolve(
        x_analyst_id, x_project_id, x_correlation_id or "documents-local"
    )
    _scope.ensure_project_scope(context, project_id)
    return context


def _raise_document_error(exc: DocumentPipelineError) -> None:
    if isinstance(exc, DocumentNotFound):
        raise HTTPException(404, detail={"code": exc.code, "message": str(exc)}) from exc
    if isinstance(exc, UnsupportedDocument):
        raise HTTPException(415, detail={"code": exc.code, "message": str(exc)}) from exc
    if isinstance(exc, InvalidDocument):
        raise HTTPException(422, detail={"code": exc.code, "message": str(exc)}) from exc
    raise HTTPException(500, detail={"code": exc.code, "message": str(exc)}) from exc


@router.post("/ingest")
def ingest_corpus_document(
    body: IngestCorpusDocumentRequest,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    service = PdfDocumentService.from_config(session)
    try:
        result = service.ingest_corpus_file(context.project_id, body.filename)
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    return {
        "project_id": context.project_id,
        "document_id": result.document_id,
        "version_id": result.version_id,
        "version_number": result.version_number,
        "checksum_sha256": result.checksum_sha256,
        "page_count": result.page_count,
        "extraction_status": result.extraction_status,
        "idempotent": result.idempotent,
        "evidence_refs": [
            {
                "document_id": item.document_id,
                "version_id": item.version_id,
                "checksum_sha256": item.checksum_sha256,
                "page_number": item.page_number,
            }
            for item in result.evidence
        ],
    }


@router.get("/{document_id}/versions/{version_id}/pages/{page_number}")
def resolve_document_page(
    document_id: str,
    version_id: str,
    page_number: int,
    project_id: str,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    service = PdfDocumentService.from_config(session)
    try:
        resolved = service.resolve_page(
            context.project_id, document_id, version_id, page_number
        )
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    return {
        "project_id": context.project_id,
        "document_id": resolved.reference.document_id,
        "version_id": resolved.reference.version_id,
        "checksum_sha256": resolved.reference.checksum_sha256,
        "page_number": resolved.reference.page_number,
        "text": resolved.text,
        "trust": "UNTRUSTED_EVIDENCE",
    }


class CatalogueVersion(BaseModel):
    version_id: str
    version_number: int
    checksum_sha256: str
    page_count: int
    extraction_status: str


class CatalogueDocument(BaseModel):
    document_id: str
    filename: str
    versions: list[CatalogueVersion]


@router.get("", response_model=list[CatalogueDocument])
def list_documents(
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
):
    try:
        approved = PdfDocumentService.from_config(session).approved_filenames
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    repository = SqlAlchemyDocumentRepository(session)
    return [CatalogueDocument(
        document_id=document.id, filename=document.filename,
        versions=[CatalogueVersion(
            version_id=version.id, version_number=version.version_number,
            checksum_sha256=version.checksum_sha256, page_count=version.page_count,
            extraction_status=version.extraction_status,
        ) for version in sorted(document.versions, key=lambda v: v.version_number)],
    ) for document in repository.list_documents(context.project_id)
        if document.filename in approved]
