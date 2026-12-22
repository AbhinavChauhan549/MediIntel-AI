
from pydantic import BaseModel, Field


class ObservationReviewRequest(BaseModel):

    action: str = Field(
        pattern="^(approve|reject|edit)$"
    )

    test_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150
    )

    value_text: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    unit: str | None = Field(
        default=None,
        max_length=50
    )

    reference_range: str | None = Field(
        default=None,
        max_length=150
    )

    reviewer_comment: str | None = Field(
        default=None,
        max_length=1000
    )


class MentionReviewRequest(BaseModel):

    action: str = Field(
        pattern="^(approve|reject|edit)$"
    )

    entity_text: str | None = Field(
        default=None,
        min_length=1,
        max_length=255
    )

    entity_type: str | None = Field(
        default=None,
        pattern="^(medication|diagnosis)$"
    )

    context: str | None = Field(
        default=None,
        max_length=10000
    )

    reviewer_comment: str | None = Field(
        default=None,
        max_length=1000
    )
