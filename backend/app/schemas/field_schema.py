from pydantic import BaseModel, Field


class FieldCorrectionRequest(BaseModel):
    corrected_value: str = Field(
        description="The manually corrected field value."
    )