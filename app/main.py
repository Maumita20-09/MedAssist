"""
main.py — FastAPI admin application entrypoint (port 8000).

Handles: patient registration, triage, and doctor notes.
Patient chat lives in patient_app.py on port 8080.

Start with:
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import os

from app.routes import registration, doctor
from app.patient_app import patient_app

app = FastAPI(
    title="AI Patient Management System — Admin",
    description=(
        "Admin & doctor portal (port 8000). "
        "Patient chat runs on port 8080 via patient_app.py or mounted under /portal. "
        "NOT a certified medical device."
    ),
    version="0.1.0",
)

# ---------------------------------------------------------------------------
# Register route modules & mount patient portal
# ---------------------------------------------------------------------------

app.include_router(registration.router)
app.include_router(doctor.router)
app.mount("/portal", patient_app)

# ---------------------------------------------------------------------------
# Root — simple landing page
# ---------------------------------------------------------------------------

_TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")
templates = Jinja2Templates(directory=_TEMPLATES_DIR)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def root(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


# ---------------------------------------------------------------------------
# Health-check (useful for confirming the server is up)
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok", "portal": "admin"}
