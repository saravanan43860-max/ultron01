import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.project import ProjectOut


class ProjectSessionCreate(BaseModel):
    project_id: uuid.UUID
    access_token: str = Field(min_length=32, max_length=256)


class ProjectSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    project: ProjectOut
    expires_at: datetime
