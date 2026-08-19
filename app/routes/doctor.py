"""
routes/doctor.py — POST /doctor/{patient_id}/{visit_id}

Lets a doctor enter (or update) a diagnosis, notes, medications, and surgical
info for a specific visit.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import os

from app.models import DoctorUpdateRequest, DoctorUpdateResponse
from app import db

router = APIRouter()

_TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)


# ---------------------------------------------------------------------------
# HTML Dashboard & Form (GET)
# ---------------------------------------------------------------------------

@router.get("/doctor", response_class=HTMLResponse, include_in_schema=False)
async def doctor_dashboard(request: Request):
    data = db.load_data()
    all_records = []
    for patient in data.get("patients", []):
        for visit in patient.get("visits", []):
            all_records.append({
                "patient_id": patient["id"],
                "name": patient["name"],
                "age": patient["age"],
                "admission_date": patient["admission_date"],
                "visit_id": visit["visit_id"],
                "triage_tier": visit["triage_tier"],
                "diagnosis": visit.get("diagnosis", ""),
                "is_post_surgical": visit.get("is_post_surgical", False),
                "surgery_type": visit.get("surgery_type", None),
                "vitals": visit.get("vitals", None)
            })
    triage_order = {"emergency": 0, "urgent": 1, "routine": 2}
    all_records.sort(key=lambda x: (triage_order.get(x["triage_tier"], 3), -x["patient_id"]))
    return templates.TemplateResponse(request, "doctor_dashboard.html", {"all_records": all_records})


@router.get(
    "/doctor/{patient_id}/{visit_id}",
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def doctor_form(request: Request, patient_id: int, visit_id: int):
    visit = db.get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")
    data = db.load_data()
    patient = next((p for p in data["patients"] if p["id"] == patient_id), None)
    if patient is None:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found.")
    patient_age = patient["age"]
    patient_name = patient["name"]
    return templates.TemplateResponse(
        request, "doctor.html",
        {
            "patient_id": patient_id, 
            "visit_id": visit_id, 
            "visit": visit, 
            "patient_age": patient_age,
            "patient_name": patient_name
        },
    )


# ---------------------------------------------------------------------------
# JSON API (POST)
# ---------------------------------------------------------------------------

@router.post("/doctor/{patient_id}/{visit_id}", response_model=DoctorUpdateResponse)
async def update_doctor_notes(
    patient_id: int,
    visit_id: int,
    payload: DoctorUpdateRequest,
):
    """Merge doctor-supplied data into the visit record."""
    visit = db.get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(
            status_code=404,
            detail=f"Visit {visit_id} for patient {patient_id} not found.",
        )

    updates = {
        "diagnosis": payload.diagnosis,
        "doctor_notes": payload.doctor_notes,
        "medications": [m.model_dump() for m in payload.medications],
        "is_post_surgical": payload.is_post_surgical,
        "surgery_type": payload.surgery_type,
    }
    if payload.vitals:
        updates["vitals"] = payload.vitals

    try:
        db.update_visit(patient_id, visit_id, updates)
        db.log_event(
            patient_id,
            visit_id,
            "CHART_UPDATE",
            f"Diagnosis set to '{payload.diagnosis}' and medications updated."
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    return DoctorUpdateResponse(patient_id=patient_id, visit_id=visit_id)


@router.get(
    "/doctor/report/{patient_id}/{visit_id}",
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def doctor_visit_report(request: Request, patient_id: int, visit_id: int):
    visit = db.get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")

    data = db.load_data()
    patient = next((p for p in data["patients"] if p["id"] == patient_id), None)
    if patient is None:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found.")
    patient_name = patient["name"]
    patient_age = patient["age"]
    admission_date = patient["admission_date"]

    return templates.TemplateResponse(
        request,
        "visit_report.html",
        {
            "patient_id": patient_id,
            "visit_id": visit_id,
            "patient_name": patient_name,
            "patient_age": patient_age,
            "admission_date": admission_date,
            "triage_tier": visit.get("triage_tier", "unknown"),
            "diagnosis": visit.get("diagnosis", ""),
            "doctor_notes": visit.get("doctor_notes", ""),
            "medications": visit.get("medications", []),
            "symptoms": visit.get("symptoms", {}),
            "pain_scale": visit.get("symptoms", {}).get("pain_scale", 0),
            "duration_days": visit.get("symptoms", {}).get("duration_days", 0),
            "is_post_surgical": visit.get("is_post_surgical", False),
            "surgery_type": visit.get("surgery_type", ""),
            "is_doctor": True,
        },
    )
