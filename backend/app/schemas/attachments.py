from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AttachmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    public_id: UUID
    entity_type: str
    entity_public_id: str
    original_filename: str
    content_type: str
    size_bytes: int
    sha256: str
    row_version: int
    created_at: datetime


class AttachmentPage(BaseModel):
    items: list[AttachmentResponse]
    total: int
    page: int
    page_size: int
