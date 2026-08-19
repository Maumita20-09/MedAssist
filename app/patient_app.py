"""
patient_app.py — Separate FastAPI application for the patient-facing portal.

Run on port 8080 (separate from the admin/doctor app on 8000):
    uvicorn app.patient_app:patient_app --port 8080 --reload

This app handles:
  - Patient login with secure HMAC signature cookie verification
  - Persistent patient chat scoped strictly to their visit record with full conversation memory
  - Logout functionality to clear session cookies
"""

from __future__ import annotations

import asyncio
import hmac
import hashlib
import logging
import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Request, Form, Cookie, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.db import get_visit, load_data, update_visit, log_event
from app.safety_rules import check_emergency
from app.llm_client import get_llm_chat_response
from app.models import ChatRequest, ChatResponse, ChecklistUpdateRequest, ChecklistUpdateResponse

logger = logging.getLogger(__name__)

patient_app = FastAPI(
    title="Patient Portal",
    description="Patient-facing login and chat portal with secure session management. Runs on port 8080.",
    version="1.0.0",
)

_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)

# HMAC Cryptographic Secret Key for signing patient session cookies.
# Prevents patients from bypassing login by altering URL parameters.
# Load from environment variable; warn if using the insecure fallback.
_FALLBACK_SECRET = b"medassist_ai_system_super_secret_key_12345"
_env_secret = os.environ.get("MEDASSIST_SECRET_KEY")
if _env_secret:
    SECRET_KEY = _env_secret.encode() if isinstance(_env_secret, str) else _env_secret
else:
    SECRET_KEY = _FALLBACK_SECRET
    logger.warning(
        "MEDASSIST_SECRET_KEY environment variable is not set. "
        "Using the insecure hardcoded fallback key. "
        "Set MEDASSIST_SECRET_KEY to a strong random value in production."
    )


# ---------------------------------------------------------------------------
# Cryptographic Session Signature Helpers
# ---------------------------------------------------------------------------

def sign_session(patient_id: int, visit_id: int) -> str:
    """Generate a signed session token: 'patient_id:visit_id:hex_signature'."""
    msg = f"{patient_id}:{visit_id}".encode()
    sig = hmac.new(SECRET_KEY, msg, hashlib.sha256).hexdigest()
    return f"{patient_id}:{visit_id}:{sig}"


def verify_session(cookie_value: str) -> Optional[tuple[int, int]]:
    """Verify session token signature. Returns (patient_id, visit_id) if valid."""
    try:
        parts = cookie_value.split(":")
        if len(parts) != 3:
            return None
        pid_str, vid_str, sig = parts
        msg = f"{pid_str}:{vid_str}".encode()
        expected_sig = hmac.new(SECRET_KEY, msg, hashlib.sha256).hexdigest()
        if hmac.compare_digest(sig, expected_sig):
            return int(pid_str), int(vid_str)
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# System-prompt builder — scoped strictly to ONE visit.
# ---------------------------------------------------------------------------

def _build_system_prompt(visit: dict) -> str:
    meds = visit.get("medications") or []
    if meds:
        med_lines = "\n".join(
            f"  • {m.get('name', '?')} — {m.get('dose', '?')}, "
            f"{m.get('frequency', '?')}, {m.get('timing', '?').replace('_', ' ')}"
            for m in meds
        )
    else:
        med_lines = "  (no medications recorded yet)"

    return (
        "You are a patient-facing assistant for a single hospital patient. You may\n"
        "only discuss the following record. Do not invent information.\n\n"
        f"Diagnosis: {visit.get('diagnosis') or '(not yet recorded)'}\n"
        f"Doctor notes: {visit.get('doctor_notes') or '(not yet recorded)'}\n"
        f"Prescribed medications:\n{med_lines}\n"
        f"Triage tier: {visit.get('triage_tier', 'unknown')}\n\n"
        "Rules:\n"
        "- Only describe medications, doses, and timing exactly as listed above.\n"
        "- Never suggest a medication that is not in this list.\n"
        "- For general non-drug advice (e.g. rest, gentle stretching for back pain),\n"
        "  you may offer it, but always add 'check with your doctor' for anything\n"
        "  beyond this record.\n"
        "- If asked anything outside this record, say you don't have that information\n"
        "  and the patient should ask their doctor."
    )


# ---------------------------------------------------------------------------
# Login — GET (form) / POST (validate + sign + redirect)
# ---------------------------------------------------------------------------

@patient_app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def login_page(request: Request, error: str = ""):
    return templates.TemplateResponse(request, "patient_login.html", {"error": error})


@patient_app.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    """Validate credentials and drop a secure HttpOnly session cookie."""
    data = load_data()
    patient = None
    for p in data.get("patients", []):
        if p.get("username") == username and p.get("password") == password:
            patient = p
            break

    if patient is None:
        return templates.TemplateResponse(
            request,
            "patient_login.html",
            {
                "error": "Invalid username or password. Please try again."
            },
        )

    visits = patient.get("visits", [])
    if not visits:
        return templates.TemplateResponse(
            request,
            "patient_login.html",
            {
                "error": "No clinical visits found for this patient. Please contact staff."
            },
        )

    latest_visit = visits[-1]
    patient_id = patient["id"]
    visit_id = latest_visit["visit_id"]

    # Generate signed redirect response
    response = RedirectResponse(
        url=f"/chat/{patient_id}/{visit_id}", status_code=303
    )
    session_token = sign_session(patient_id, visit_id)
    response.set_cookie(
        key="patient_session",
        value=session_token,
        httponly=True,
        max_age=7200,  # 2 hours session window
        samesite="lax",
        secure=False   # Set True in production over HTTPS
    )
    try:
        log_event(patient_id, visit_id, "PATIENT_LOGIN", "Patient logged in to chat portal.")
    except ValueError:
        pass  # Non-fatal: proceed even if audit log fails
    return response


# ---------------------------------------------------------------------------
# Logout — Clear session cookie and redirect
# ---------------------------------------------------------------------------

@patient_app.get("/logout", include_in_schema=False)
async def logout():
    response = RedirectResponse(url="/")
    response.delete_cookie(key="patient_session")
    return response


# ---------------------------------------------------------------------------
# Chat UI — GET (Protected by session verification)
# ---------------------------------------------------------------------------

@patient_app.get(
    "/chat/{patient_id}/{visit_id}",
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def patient_chat_ui(
    request: Request,
    patient_id: int,
    visit_id: int,
    patient_session: Optional[str] = Cookie(None),
):
    # Security Gate: verify signed cookie and make sure it matches request parameters
    if not patient_session:
        return RedirectResponse(url="/?error=Access+denied.+Please+login+first.", status_code=303)
    
    verified = verify_session(patient_session)
    if not verified or verified[0] != patient_id or verified[1] != visit_id:
        return RedirectResponse(url="/?error=Session+expired+or+invalid.+Please+login+again.", status_code=303)

    visit = get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")

    # Fetch patient name
    data = load_data()
    patient_name = next(
        (p["name"] for p in data["patients"] if p["id"] == patient_id), "Patient"
    )

    # Render layout with conversation history
    chat_history = visit.get("chat_history", [])

    return templates.TemplateResponse(
        request,
        "patient_chat.html",
        {
            "patient_id": patient_id,
            "visit_id": visit_id,
            "patient_name": patient_name,
            "triage_tier": visit.get("triage_tier", "unknown"),
            "is_post_surgical": visit.get("is_post_surgical", False),
            "chat_history": chat_history,
            "medications": visit.get("medications", []),
            "meds_checked": visit.get("meds_checked", []),
            "recovery_checked": visit.get("recovery_checked", {}),
        },
    )


# ---------------------------------------------------------------------------
# Chat API — POST (Protected by session verification)
# ---------------------------------------------------------------------------

@patient_app.post("/chat/{patient_id}/{visit_id}", response_model=ChatResponse)
async def patient_chat_api(
    patient_id: int,
    visit_id: int,
    payload: ChatRequest,
    patient_session: Optional[str] = Cookie(None),
):
    # API Security Gate
    if not patient_session:
        raise HTTPException(status_code=401, detail="Missing session credentials.")
    
    verified = verify_session(patient_session)
    if not verified or verified[0] != patient_id or verified[1] != visit_id:
        raise HTTPException(status_code=403, detail="Unauthorized access or invalid session.")

    visit = get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit record not found.")

    chat_history = visit.get("chat_history", [])

    # 1. Safety rules check
    emergency_tier = check_emergency(payload.message, visit)
    if emergency_tier:
        # Save emergency state in history to preserve visual timeline
        chat_history.append({"role": "user", "content": payload.message})
        chat_history.append({"role": "emergency", "content": "emergency_call_911"})
        update_visit(patient_id, visit_id, {"chat_history": chat_history})
        try:
            log_event(patient_id, visit_id, "EMERGENCY_TRIGGERED", f"Emergency triggered by patient text: '{payload.message}'.")
        except ValueError:
            pass  # Non-fatal: emergency response must still be returned
        return ChatResponse(type="emergency", action="call_911")

    # 2. Build model prompt with conversational context
    system_prompt = _build_system_prompt(visit)
    
    # Format conversational context for Llama chat:
    # Filter only standard user & assistant role messages from stored log
    api_messages = [{"role": "system", "content": system_prompt}]
    for msg in chat_history:
        if msg.get("role") in ("user", "assistant"):
            api_messages.append({"role": msg["role"], "content": msg["content"]})
            
    # Append the current message
    api_messages.append({"role": "user", "content": payload.message})

    try:
        reply = await asyncio.to_thread(get_llm_chat_response, api_messages)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    # Append new turn to history database
    chat_history.append({"role": "user", "content": payload.message})
    chat_history.append({"role": "assistant", "content": reply})
    update_visit(patient_id, visit_id, {"chat_history": chat_history})

    return ChatResponse(type="reply", content=reply)


# ---------------------------------------------------------------------------
# Patient Checklist API — POST (Protected by session verification)
# ---------------------------------------------------------------------------

@patient_app.post(
    "/api/patient/{patient_id}/{visit_id}/checklist",
    response_model=ChecklistUpdateResponse,
)
async def update_patient_checklist(
    patient_id: int,
    visit_id: int,
    payload: ChecklistUpdateRequest,
    patient_session: Optional[str] = Cookie(None),
):
    """Save medication intake and clinical recovery checklist state to database."""
    if not patient_session:
        raise HTTPException(status_code=401, detail="Missing session credentials.")

    verified = verify_session(patient_session)
    if not verified or verified[0] != patient_id or verified[1] != visit_id:
        raise HTTPException(status_code=403, detail="Unauthorized access or invalid session.")

    visit = get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit record not found.")

    updates = {}
    if payload.meds_checked is not None:
        updates["meds_checked"] = payload.meds_checked
    if payload.recovery_checked is not None:
        current_recovery = visit.get("recovery_checked", {})
        current_recovery.update(payload.recovery_checked)
        updates["recovery_checked"] = current_recovery

    if updates:
        update_visit(patient_id, visit_id, updates)

    updated_visit = get_visit(patient_id, visit_id) or {}
    return ChecklistUpdateResponse(
        status="ok",
        meds_checked=updated_visit.get("meds_checked", []),
        recovery_checked=updated_visit.get("recovery_checked", {}),
    )



# ---------------------------------------------------------------------------
# Patient Visit Summary Report — GET (Protected by session verification)
# ---------------------------------------------------------------------------

@patient_app.get(
    "/report/{patient_id}/{visit_id}",
    response_class=HTMLResponse,
    include_in_schema=False,
)
async def patient_visit_report(
    request: Request,
    patient_id: int,
    visit_id: int,
    patient_session: Optional[str] = Cookie(None),
):
    # Security Gate: verify signed cookie and make sure it matches request parameters
    if not patient_session:
        return RedirectResponse(url="/?error=Access+denied.+Please+login+first.", status_code=303)
    
    verified = verify_session(patient_session)
    if not verified or verified[0] != patient_id or verified[1] != visit_id:
        return RedirectResponse(url="/?error=Session+expired+or+invalid.+Please+login+again.", status_code=303)

    visit = get_visit(patient_id, visit_id)
    if visit is None:
        raise HTTPException(status_code=404, detail="Visit not found.")

    data = load_data()
    patient = next((p for p in data["patients"] if p["id"] == patient_id), None)
    patient_name = patient["name"] if patient else "Patient"
    patient_age = patient["age"] if patient else 0
    admission_date = patient["admission_date"] if patient else ""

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
            "is_doctor": False,
        },
    )

# ---------------------------------------------------------------------------
# Public Chat (No Login) Symptom Checker — POST
# ---------------------------------------------------------------------------

_PUBLIC_SYSTEM_PROMPT = (
    "You are MedAssist's Public Health Assistant. You provide helpful, general, educational\n"
    "information about symptoms and wellness. You are not a doctor and cannot diagnose.\n"
    "Rules:\n"
    "- Provide clear, concise, objective answers.\n"
    "- Always add a clear disclaimer at the end of every answer: 'This information is educational\n"
    "  only. Consult a physician for medical advice.'\n"
    "- If severe emergency symptoms (e.g., chest pain, shortness of breath, heavy bleeding) are described,\n"
    "  immediately tell the user to go to the nearest emergency room or call emergency services (911)."
)

@patient_app.post("/public-chat", response_model=ChatResponse)
async def public_chat_api(payload: ChatRequest):
    """Handle chat messages for public users without credentials."""
    # Safety Check: runs universal red flag filters using an empty visit record
    emergency_tier = check_emergency(payload.message, {})
    if emergency_tier:
        return ChatResponse(type="emergency", action="call_911")

    messages = [
        {"role": "system", "content": _PUBLIC_SYSTEM_PROMPT},
        {"role": "user", "content": payload.message}
    ]

    try:
        reply = await asyncio.to_thread(get_llm_chat_response, messages)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    return ChatResponse(type="reply", content=reply)
# ---------------------------------------------------------------------------
# Demo Patients API — returns recent credentials for easy portal testing
# ---------------------------------------------------------------------------

@patient_app.get("/api/demo-patients", include_in_schema=False)
async def get_demo_patients():
    """Return recent registered patients for 1-click quick demo login."""
    data = load_data()
    demo_list = []
    for p in reversed(data.get("patients", [])):
        visits = p.get("visits", [])
        latest_tier = visits[-1].get("triage_tier", "routine") if visits else "routine"
        demo_list.append({
            "id": p.get("id"),
            "name": p.get("name"),
            "username": p.get("username"),
            "password": p.get("password"),
            "triage_tier": latest_tier,
        })
    return {"patients": demo_list[:5]}


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@patient_app.get("/health")
async def health():
    return {"status": "ok", "portal": "patient"}

