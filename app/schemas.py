from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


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

from .constants import SampleStatus

SAMPLE_TYPES = {"blood", "urine", "serum", "plasma", "saliva"}


class SampleCreate(BaseModel):
    patient_id: int
    sample_type: str

    @field_validator("sample_type")
    @classmethod
    def valid_type(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in SAMPLE_TYPES:
            raise ValueError(f"sample_type must be one of {sorted(SAMPLE_TYPES)}")
        return v


class StatusUpdate(BaseModel):
    status: SampleStatus


class SampleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sample_code: str | None
    patient_id: int
    sample_type: str
    status: str
    collected_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int | None
    action: str
    entity_type: str
    entity_id: int | None
    old_value: str | None
    new_value: str | None
    timestamp: datetime

class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    role: str

class TestCreate(BaseModel):
    sample_id: int
    test_name: str = Field(min_length=1, max_length=100)
    unit: str | None = None
    reference_range: str | None = None


class ResultIn(BaseModel):
    result: float = Field(allow_inf_nan=False)


class TestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sample_id: int
    test_name: str
    unit: str | None
    reference_range: str | None
    result: float | None
    status: str