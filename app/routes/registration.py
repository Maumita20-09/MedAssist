"""
routes/registration.py — POST /register

Accepts patient demographics + symptoms, runs the triage classifier,
creates the patient and first visit record, and returns the assigned tier.
"""

from __future__ import annotations

import os
import re
import random
from datetime import date

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.models import RegisterRequest, RegisterResponse
from app.triage_classifier import predict as triage_predict
from app import db

router = APIRouter()

_TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)


# ---------------------------------------------------------------------------
# HTML form (GET)
# ---------------------------------------------------------------------------

@router.get("/register", response_class=HTMLResponse, include_in_schema=False)
async def register_form(request: Request):
    return templates.TemplateResponse(request, "register.html", {})


# ---------------------------------------------------------------------------
# Credential generator
# ---------------------------------------------------------------------------

def generate_credentials(name: str) -> tuple[str, str]:
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", "", name).strip().lower()
    base_username = re.sub(r"\s+", "_", cleaned)
    if not base_username:
        base_username = "patient"
    suffix = random.randint(100, 999)
    username = f"{base_username}_{suffix}"
    pin = random.randint(1000, 9999)
    password = f"MA-{pin}"
    return username, password


# ---------------------------------------------------------------------------
# Date validation helper
# ---------------------------------------------------------------------------

def _validate_date(date_str: str) -> str:
    """Return *date_str* if it's a valid YYYY-MM-DD string, otherwise return
    today's date as a fallback."""
    try:
        parsed = date.fromisoformat(date_str)
        # Reject obviously wrong years (e.g. year 0 or far future)
        if not (1900 <= parsed.year <= date.today().year + 1):
            raise ValueError("Year out of plausible range")
        return str(parsed)
    except (ValueError, TypeError):
        return str(date.today())


# ---------------------------------------------------------------------------
# JSON API (POST)
# ---------------------------------------------------------------------------

@router.post("/register", response_model=RegisterResponse)
async def register_patient(payload: RegisterRequest):
    """Intake a new patient, classify triage tier, persist to JSON store."""

    symptoms_flat = payload.symptoms.model_dump()
    # Augment with patient-level fields the classifier needs.
    symptoms_flat["age"] = payload.age
    symptoms_flat["is_post_surgical"] = payload.is_post_surgical

    try:
        tier = triage_predict(symptoms_flat)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Triage classifier error: {exc}")

    username, password = generate_credentials(payload.name)

    admission_date = _validate_date(payload.admission_date or "")

    # Build patient record.
    patient = {
        "name": payload.name,
        "username": username,
        "password": password,
        "age": payload.age,
        "admission_date": admission_date,
        "visits": [],
    }
    saved_patient = db.add_patient(patient)

    # Build first visit record.
    visit = {
        "symptoms": payload.symptoms.model_dump(),
        "triage_tier": tier,
        "is_post_surgical": payload.is_post_surgical,
        "surgery_type": payload.surgery_type,
        "vitals": payload.vitals or {
            "blood_pressure": "120/80",
            "heart_rate": 72,
            "temperature": 98.6,
            "o2_saturation": 98
        },
        "diagnosis": "",
        "doctor_notes": "",
        "medications": [],
        "audit_logs": []
    }
    saved_visit = db.add_visit(saved_patient["id"], visit)

    # Log the registration event trail
    try:
        db.log_event(
            saved_patient["id"],
            saved_visit["visit_id"],
            "PATIENT_REGISTRATION",
            f"Registered '{payload.name}'. ML Triage Tier: {tier.upper()}.",
        )
    except ValueError:
        pass  # Non-fatal: registration succeeded even if audit log fails

    return RegisterResponse(
        patient_id=saved_patient["id"],
        visit_id=saved_visit["visit_id"],
        triage_tier=tier,
        username=username,
        password=password,
    )
