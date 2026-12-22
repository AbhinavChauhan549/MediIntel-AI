from datetime import datetime, date

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    mime_type: str
    file_size: int
    status: str

    # Patient information
    patient_id: int | None

    # Clinical report information
    report_date: date | None
    condition_name: str | None

    # Upload information
    uploaded_at: datetime

    # Classification information
    document_type: str
    classification_confidence: float | None
    classification_method: str | None

    model_config = ConfigDict(from_attributes=True)