from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from starlette.concurrency import run_in_threadpool

from app.agent.errors import WorkflowNotFound
from app.agent.models import WorkflowRecord
from app.agent.repository import WorkflowRepository
from app.auth.context import (
    LocalProjectMembershipResolver,
    RequestContext,
    ResourceScopeGuard,
)
from app.config import settings
from app.documents.errors import (
    DocumentConflict,
    DocumentNotFound,
    DocumentPipelineError,
    InvalidDocument,
    UnsupportedDocument,
)
from app.documents.models import DocumentVersionRecord
from app.documents.repository import SqlAlchemyDocumentRepository
from app.documents.service import PdfDocumentService
from app.documents.uploads import SourceFormat, UploadedDocuments, source_format, upload_key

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


def get_upload_workflow(
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
    workflow_id: UUID | None = None,
) -> WorkflowRecord | None:
    if workflow_id is None:
        return None
    record = WorkflowRepository(session).get(str(workflow_id), context.project_id)
    if record.analyst_id != context.analyst_id:
        raise WorkflowNotFound()
    return record


def _raise_document_error(exc: DocumentPipelineError) -> None:
    if isinstance(exc, DocumentConflict):
        raise HTTPException(409, detail={"code": exc.code, "message": str(exc)}) from exc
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
        if document.source_key == document.filename and document.filename in approved]


class UploadedVersion(BaseModel):
    version_id: str
    version_number: int
    checksum_sha256: str
    fragment_count: int
    extraction_status: str


class UploadResult(UploadedVersion):
    document_id: str
    filename: str
    format: SourceFormat
    idempotent: bool


class UploadedSource(BaseModel):
    document_id: str
    filename: str
    format: SourceFormat
    versions: list[UploadedVersion]


class UploadedFragment(BaseModel):
    document_id: str
    version_id: str
    checksum_sha256: str
    number: int
    location: str
    text: str
    truncated: bool
    trust: str = "UNTRUSTED_EVIDENCE"


def _upload_version(version: DocumentVersionRecord) -> UploadedVersion:
    return UploadedVersion(
        version_id=version.id, version_number=version.version_number,
        checksum_sha256=version.checksum_sha256, fragment_count=version.page_count,
        extraction_status=version.extraction_status,
    )


@router.post(
    "/uploads",
    response_model=UploadResult,
    openapi_extra={"requestBody": {"required": True, "content": {
        "application/octet-stream": {"schema": {"type": "string", "format": "binary"}},
    }}},
)
async def upload_source(
    request: Request,
    response: Response,
    filename: Annotated[str, Query(min_length=1, max_length=255)],
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
    workflow: Annotated[WorkflowRecord | None, Depends(get_upload_workflow)],
):
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != (
        "application/octet-stream"
    ):
        raise HTTPException(415, detail={
            "code": "UNSUPPORTED_DOCUMENT", "message": "Send the file as application/octet-stream",
        })
    try:
        format = source_format(filename)
        content = bytearray()
        async for chunk in request.stream():
            if len(content) + len(chunk) > settings.document_max_bytes:
                raise HTTPException(413, detail={
                    "code": "FILE_TOO_LARGE", "message": "File exceeds the configured byte limit",
                })
            content.extend(chunk)

        def persist():
            service = UploadedDocuments.from_config(session)
            version, idempotent = service.upload(
                context.project_id, filename, bytes(content),
                workflow_id=workflow.id if workflow else None,
            )
            return UploadResult(
                **_upload_version(version).model_dump(), document_id=version.document_id,
                filename=filename, format=format, idempotent=idempotent,
            )

        result = await run_in_threadpool(persist)
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    response.headers["Cache-Control"] = "no-store"
    return result


@router.get("/uploads", response_model=list[UploadedSource])
def list_uploads(
    response: Response,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
    workflow: Annotated[WorkflowRecord | None, Depends(get_upload_workflow)],
):
    response.headers["Cache-Control"] = "no-store"
    repository = SqlAlchemyDocumentRepository(session)
    workflow_id = workflow.id if workflow else None
    legacy_versions = set()
    if workflow:
        legacy_versions.update(
            turn["source_review"]["version_id"] for turn in workflow.snapshot.get("turns", [])
            if turn.get("source_review")
        )
        legacy_versions.update(
            event["version_id"]
            for event in workflow.snapshot.get("evidence_first", {}).get("attachments", [])
        )
    sources = []
    for document in repository.list_documents(context.project_id):
        if document.source_key == upload_key(document.filename, workflow_id):
            versions = document.versions
        elif document.source_key == upload_key(document.filename, None):
            versions = [version for version in document.versions if version.id in legacy_versions]
        else:
            continue
        if versions:
            sources.append(UploadedSource(
                document_id=document.id, filename=document.filename,
                format=source_format(document.filename),
                versions=[_upload_version(version) for version in
                          sorted(versions, key=lambda version: version.version_number)],
            ))
    return sources


@router.get(
    "/uploads/{document_id}/versions/{version_id}/fragments/{number}",
    response_model=UploadedFragment,
)
def read_uploaded_fragment(
    response: Response,
    document_id: str,
    version_id: str,
    number: int,
    context: Annotated[RequestContext, Depends(get_context)],
    session: Annotated[Session, Depends(get_session)],
    workflow: Annotated[WorkflowRecord | None, Depends(get_upload_workflow)],
):
    try:
        source, version = UploadedDocuments.from_config(session).resolve_fragment(
            context.project_id, document_id, version_id, number,
            workflow_id=workflow.id if workflow else None,
        )
    except DocumentPipelineError as exc:
        _raise_document_error(exc)
    response.headers["Cache-Control"] = "no-store"
    preview_limit = 8_000
    return UploadedFragment(
        document_id=document_id, version_id=version_id, checksum_sha256=version.checksum_sha256,
        number=number, location=source.location, text=source.text[:preview_limit],
        truncated=len(source.text) > preview_limit,
    )
