"""
models.py — Pydantic request / response models for every route.
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared sub-models
# ---------------------------------------------------------------------------

class Symptoms(BaseModel):
    chest_pain: bool = False
    fever: bool = False
    shortness_of_breath: bool = False
    nausea: bool = False
    dizziness: bool = False
    pain_scale: int = Field(default=0, ge=0, le=10)
    duration_days: int = Field(default=0, ge=0)


class Medication(BaseModel):
    name: str
    dose: str
    frequency: str
    timing: Literal["before_food", "after_food"]


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

class RegisterRequest(BaseModel):
    name: str
    age: int = Field(ge=0, le=130)
    admission_date: str               # YYYY-MM-DD
    symptoms: Symptoms
    is_post_surgical: bool = False
    surgery_type: Optional[Literal["cardiac", "neuro"]] = None
    vitals: Optional[dict] = None


class RegisterResponse(BaseModel):
    patient_id: int
    visit_id: int
    triage_tier: Literal["routine", "urgent", "emergency"]
    username: str
    password: str


# ---------------------------------------------------------------------------
# Doctor update
# ---------------------------------------------------------------------------

class DoctorUpdateRequest(BaseModel):
    diagnosis: str
    doctor_notes: str
    medications: list[Medication]
    is_post_surgical: bool = False
    surgery_type: Optional[Literal["cardiac", "neuro"]] = None
    vitals: Optional[dict] = None


class DoctorUpdateResponse(BaseModel):
    patient_id: int
    visit_id: int
    status: str = "updated"


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    type: Literal["reply", "emergency"]
    content: Optional[str] = None   # set when type == "reply"
    action: Optional[str] = None    # set when type == "emergency"


# ---------------------------------------------------------------------------
# Checklist persistence
# ---------------------------------------------------------------------------

class ChecklistUpdateRequest(BaseModel):
    meds_checked: Optional[list[bool]] = None
    recovery_checked: Optional[dict[str, bool]] = None


class ChecklistUpdateResponse(BaseModel):
    status: str = "ok"
    meds_checked: list[bool] = Field(default_factory=list)
    recovery_checked: dict[str, bool] = Field(default_factory=dict)

