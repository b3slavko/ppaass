from collections.abc import Callable
from dataclasses import dataclass

from app.agent.errors import WorkflowPolicyError
from app.auth.context import RequestContext


@dataclass(frozen=True)
class ToolDescriptor:
    tool_id: str
    version: str
    side_effect: bool
    analyst_checkpoint_required: bool


class ToolPolicyGuard:
    def authorize(
        self,
        context: RequestContext,
        descriptor: ToolDescriptor,
        project_id: str,
        checkpoint_approved: bool = False,
    ) -> None:
        if context.project_id != project_id:
            raise WorkflowPolicyError(
                "Tool resource is outside the trusted project scope."
            )
        if (
            descriptor.side_effect or descriptor.analyst_checkpoint_required
        ) and not checkpoint_approved:
            raise WorkflowPolicyError(
                "An analyst checkpoint is required before this tool can run."
            )


class ToolRegistry:
    """Static allowlist; model output cannot register handlers or choose arbitrary code."""

    def __init__(self, guard: ToolPolicyGuard | None = None):
        self.guard = guard or ToolPolicyGuard()
        self._handlers: dict[str, tuple[ToolDescriptor, Callable]] = {}

    def register(self, descriptor: ToolDescriptor, handler: Callable) -> None:
        if descriptor.tool_id in self._handlers:
            raise ValueError("Tool ID is already registered")
        self._handlers[descriptor.tool_id] = (descriptor, handler)

    def execute(
        self,
        tool_id: str,
        arguments: dict,
        context: RequestContext,
        project_id: str,
        checkpoint_approved: bool = False,
    ):
        entry = self._handlers.get(tool_id)
        if entry is None:
            raise WorkflowPolicyError("Tool is not in the workflow allowlist.")
        descriptor, handler = entry
        self.guard.authorize(context, descriptor, project_id, checkpoint_approved)
        if not isinstance(arguments, dict):
            raise WorkflowPolicyError("Tool arguments must be an object.")
        return handler(arguments)
