from app.common.errors import ApplicationError


class WorkflowNotFound(ApplicationError):
    def __init__(self):
        super().__init__("NOT_FOUND", "Workflow was not found.", 404)


class WorkflowConflict(ApplicationError):
    def __init__(self, message: str = "Workflow state changed; reload before retrying."):
        super().__init__("CONFLICT", message, 409)


class WorkflowPolicyError(ApplicationError):
    def __init__(self, message: str):
        super().__init__("POLICY_NOT_SATISFIED", message, 422)
