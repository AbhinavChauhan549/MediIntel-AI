from datetime import datetime, date

from pydantic import BaseModel, ConfigDict, Field


class PatientCreate(BaseModel):
    patient_code: str = Field(min_length=1, max_length=50)
    full_name: str = Field(min_length=1, max_length=150)
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)


class PatientUpdate(BaseModel):
    patient_code: str | None = Field(
        default=None,
        min_length=1,
        max_length=50
    )
    full_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150
    )
    date_of_birth: date | None = None
    sex: str | None = Field(default=None, max_length=20)


class PatientResponse(BaseModel):
    id: int
    patient_code: str
    full_name: str
    date_of_birth: date | None
    sex: str | None
    owner_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)