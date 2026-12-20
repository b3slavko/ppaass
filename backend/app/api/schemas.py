from pydantic import BaseModel, ConfigDict


class ProjectContextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    analyst_id: str
    project_id: str
