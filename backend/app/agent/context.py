import re
from dataclasses import dataclass

from app.agent.errors import WorkflowPolicyError
from app.auth.context import RequestContext

MAX_CONTEXT_CHARS = 12_000
FINDING_REQUEST_SOURCE = "analyst-finding-request"


@dataclass(frozen=True)
class ContextSegment:
    source_id: str
    source_version: str
    content: str
    trust: str = "UNTRUSTED_EVIDENCE"
    page_number: int | None = None
    checksum_sha256: str | None = None


@dataclass(frozen=True)
class TaskContext:
    project_id: str
    analyst_id: str
    task_type: str
    segments: tuple[ContextSegment, ...]
    correlation_id: str


class ContextBuilder:
    """Build bounded context from authorized, version-pinned projections."""

    def build(
        self, actor: RequestContext, task_type: str, segments: list[dict]
    ) -> TaskContext:
        if not task_type or len(task_type) > 80:
            raise WorkflowPolicyError("Invalid task type.")
        if len(segments) > 20:
            raise WorkflowPolicyError("Context exceeds the 20-segment prototype limit.")

        result = []
        total = 0
        for item in segments:
            if item.get("project_id") != actor.project_id:
                raise WorkflowPolicyError(
                    "Context source is outside the trusted project scope."
                )
            source_id = item.get("source_id")
            version = item.get("source_version")
            content = item.get("content")
            if not all(
                isinstance(value, str) and value
                for value in (source_id, version, content)
            ):
                raise WorkflowPolicyError(
                    "Every context segment requires source, exact version and content."
                )
            total += len(content)
            if total > MAX_CONTEXT_CHARS:
                raise WorkflowPolicyError(
                    "Context exceeds the 12000-character prototype limit."
                )
            page = item.get("page_number")
            checksum = item.get("checksum_sha256")
            if page is not None or checksum is not None:
                if (
                    type(page) is not int
                    or page < 1
                    or not isinstance(checksum, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", checksum)
                ):
                    raise WorkflowPolicyError(
                        "PDF context requires a positive page and SHA-256 checksum."
                    )
            result.append(
                ContextSegment(
                    source_id, version, content,
                    page_number=page, checksum_sha256=checksum,
                )
            )

        return TaskContext(
            actor.project_id,
            actor.analyst_id,
            task_type,
            tuple(result),
            actor.correlation_id,
        )
