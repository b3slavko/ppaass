from dataclasses import dataclass

from app.common.errors import ApplicationError
from app.config import Settings


@dataclass(frozen=True)
class RequestContext:
    analyst_id: str
    project_id: str
    correlation_id: str


class LocalProjectMembershipResolver:
    """Local-only test adapter; not production authentication."""

    def __init__(self, config: Settings) -> None:
        self._config = config

    def resolve(
        self, analyst_id: str | None, project_id: str | None, correlation_id: str
    ) -> RequestContext:
        if not analyst_id or not project_id:
            raise ApplicationError(
                "CONTEXT_REQUIRED", "Analyst and project context are required.", 401
            )
        if (
            analyst_id != self._config.local_analyst_id
            or project_id != self._config.local_project_id
        ):
            raise ApplicationError(
                "ACCESS_DENIED", "The requested resource is not available.", 403
            )
        return RequestContext(analyst_id, project_id, correlation_id)


class ResourceScopeGuard:
    def ensure_project_scope(self, context: RequestContext, requested_project_id: str) -> None:
        if context.project_id != requested_project_id:
            raise ApplicationError(
                "ACCESS_DENIED", "The requested resource is not available.", 403
            )
