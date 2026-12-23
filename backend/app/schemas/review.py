
import math

from pydantic import (
    BaseModel,
    Field,
    field_validator,
    model_validator,
)


class ObservationReviewRequest(BaseModel):

    action: str = Field(
        pattern=r"^(approve|reject|edit)$"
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

    @field_validator(
        "test_name",
        "value_text",
        "unit",
        "reference_range",
        "reviewer_comment",
        mode="before"
    )
    @classmethod
    def strip_text_fields(cls, value):
        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("value_text")
    @classmethod
    def validate_numeric_value(cls, value):

        if value is None:
            return value

        try:
            numeric_value = float(value)
        except (ValueError, TypeError):
            raise ValueError(
                "Clinical observation value must be numeric."
            )

        if not math.isfinite(numeric_value):
            raise ValueError(
                "Clinical observation value must be finite."
            )

        return value

    @model_validator(mode="after")
    def validate_edit_fields(self):

        if self.action == "edit":

            if not self.test_name:
                raise ValueError(
                    "test_name is required when editing an observation."
                )

            if not self.value_text:
                raise ValueError(
                    "value_text is required when editing an observation."
                )

        return self


class MentionReviewRequest(BaseModel):

    action: str = Field(
        pattern=r"^(approve|reject|edit)$"
    )

    entity_text: str | None = Field(
        default=None,
        min_length=1,
        max_length=255
    )

    entity_type: str | None = Field(
        default=None,
        pattern=r"^(medication|diagnosis)$"
    )

    context: str | None = Field(
        default=None,
        max_length=10000
    )

    reviewer_comment: str | None = Field(
        default=None,
        max_length=1000
    )
