
from pydantic import BaseModel, ConfigDict


class ClinicalObservationResponse(BaseModel):

    id: int
    document_id: int
    document_page_id: int

    test_name: str
    value_text: str
    numeric_value: float | None
    unit: str | None
    reference_range: str | None

    source_text: str
    extraction_method: str
    confidence: float
    review_status: str

    model_config = ConfigDict(from_attributes=True)


class ClinicalMentionResponse(BaseModel):

    id: int
    document_id: int
    document_page_id: int

    entity_type: str
    entity_text: str
    context: str

    extraction_method: str
    confidence: float
    review_status: str

    model_config = ConfigDict(from_attributes=True)
