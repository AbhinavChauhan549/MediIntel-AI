
from pydantic import BaseModel, ConfigDict


class DocumentPageResponse(BaseModel):

    id: int
    document_id: int
    page_number: int
    extracted_text: str
    extraction_method: str

    model_config = ConfigDict(from_attributes=True)
