from uuid import uuid4

from fastapi import FastAPI, Header, Request
from fastapi.responses import JSONResponse

from app.agent.api import router as agent_router
from app.ai.gateway import AIError
from app.api.errors import ApplicationError, application_error_handler
from app.api.schemas import ProjectContextResponse
from app.auth.context import LocalProjectMembershipResolver, ResourceScopeGuard
from app.config import settings
from app.documents.api import router as documents_router
from app.quality.api import router as quality_router

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_exception_handler(ApplicationError, application_error_handler)
@app.exception_handler(AIError)
async def ai_error_handler(request: Request, exc: AIError):
    status = 504 if exc.code == "AI_UNKNOWN_OUTCOME" else (
        502 if exc.code in {"AI_INVALID_PROVIDER_OUTPUT", "AI_REFUSAL", "AI_RESPONSE_TOO_LARGE"}
        else 503
    )
    return JSONResponse(status_code=status, content={
        "error": {"code": exc.code, "message": str(exc)}
    })


app.include_router(agent_router)
app.include_router(documents_router)
app.include_router(quality_router)
membership = LocalProjectMembershipResolver(settings)
scope_guard = ResourceScopeGuard()


@app.middleware("http")
async def correlation_id(request: Request, call_next):
    supplied = request.headers.get("X-Correlation-ID")
    value = supplied if supplied and len(supplied) <= 128 else str(uuid4())
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = value
    return response


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/projects/{project_id}/context", response_model=ProjectContextResponse)
async def get_project_context(
    project_id: str,
    x_analyst_id: str | None = Header(default=None),
    x_project_id: str | None = Header(default=None),
    x_correlation_id: str | None = Header(default=None),
) -> JSONResponse:
    correlation = (
        x_correlation_id
        if x_correlation_id and len(x_correlation_id) <= 128
        else str(uuid4())
    )
    context = membership.resolve(x_analyst_id, x_project_id, correlation)
    scope_guard.ensure_project_scope(context, project_id)
    return JSONResponse(
        content={"analyst_id": context.analyst_id, "project_id": context.project_id},
        headers={"X-Correlation-ID": context.correlation_id},
    )
