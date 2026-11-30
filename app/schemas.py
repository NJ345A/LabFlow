from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=0, le=130)
    gender: Literal["Male", "Female", "Other"]
    contact: str | None = Field(default=None, max_length=50)


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    patient_code: str | None
    name: str
    age: int
    gender: str
    contact: str | None
    created_at: datetime