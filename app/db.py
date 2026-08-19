"""
db.py — JSON read/write helpers for data/patients.json.

KNOWN LIMITATION: File locking uses a threading.Lock, which is safe for a
single-process multi-threaded server (e.g. Uvicorn with default workers).
A multi-process production deployment would require advisory file locks
(e.g. fcntl.flock / msvcrt.locking) or a proper database.
"""

import json
import os
import threading
from typing import Any

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "patients.json")

# In-process re-entrant lock to prevent concurrent JSON read/write corruption.
_lock = threading.RLock()


# ---------------------------------------------------------------------------
# Low-level I/O
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Read and return the full JSON store. Returns an empty structure when
    the file does not yet exist."""
    with _lock:
        if not os.path.exists(DATA_PATH):
            return {"patients": []}
        with open(DATA_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)


def save_data(data: dict) -> None:
    """Overwrite the JSON store with *data* using atomic file replacement."""
    with _lock:
        data_dir = os.path.dirname(DATA_PATH)
        os.makedirs(data_dir, exist_ok=True)
        temp_path = os.path.join(data_dir, f".patients_{os.getpid()}_{threading.get_ident()}.tmp")
        with open(temp_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, default=str)
        os.replace(temp_path, DATA_PATH)


# ---------------------------------------------------------------------------
# Patient helpers
# ---------------------------------------------------------------------------

def _find_patient(data: dict, patient_id: int) -> dict | None:
    for p in data["patients"]:
        if p["id"] == patient_id:
            return p
    return None


def add_patient(patient: dict) -> dict:
    """Append *patient* to the store; auto-assigns an id and returns the saved
    patient dict."""
    with _lock:
        data = load_data()
        existing_ids = [p["id"] for p in data["patients"]]
        patient["id"] = max(existing_ids, default=0) + 1
        data["patients"].append(patient)
        save_data(data)
    return patient


# ---------------------------------------------------------------------------
# Visit helpers
# ---------------------------------------------------------------------------

def _find_visit(patient: dict, visit_id: int) -> dict | None:
    for v in patient.get("visits", []):
        if v["visit_id"] == visit_id:
            return v
    return None


def get_visit(patient_id: int, visit_id: int) -> dict | None:
    """Return a single visit dict, or None if not found."""
    data = load_data()
    patient = _find_patient(data, patient_id)
    if patient is None:
        return None
    return _find_visit(patient, visit_id)


def add_visit(patient_id: int, visit: dict) -> dict:
    """Append *visit* to the patient's visits list; auto-assigns visit_id."""
    with _lock:
        data = load_data()
        patient = _find_patient(data, patient_id)
        if patient is None:
            raise ValueError(f"Patient {patient_id} not found.")
        existing_vids = [v["visit_id"] for v in patient.get("visits", [])]
        visit["visit_id"] = max(existing_vids, default=0) + 1
        patient.setdefault("visits", []).append(visit)
        save_data(data)
    return visit


def update_visit(patient_id: int, visit_id: int, updates: dict) -> dict:
    """Merge *updates* into the visit and persist; returns the updated visit."""
    with _lock:
        data = load_data()
        patient = _find_patient(data, patient_id)
        if patient is None:
            raise ValueError(f"Patient {patient_id} not found.")
        visit = _find_visit(patient, visit_id)
        if visit is None:
            raise ValueError(f"Visit {visit_id} not found for patient {patient_id}.")
        visit.update(updates)
        save_data(data)
    return visit


def log_event(patient_id: int, visit_id: int, event_type: str, description: str) -> None:
    """Append a compliance audit event log directly to the visit record.

    Raises ValueError if the patient or visit record is not found, so that
    callers are not silently misled about missing audit trails.
    """
    from datetime import datetime
    with _lock:
        data = load_data()
        patient = _find_patient(data, patient_id)
        if patient is None:
            raise ValueError(f"log_event: Patient {patient_id} not found — event '{event_type}' not recorded.")
        visit = _find_visit(patient, visit_id)
        if visit is None:
            raise ValueError(f"log_event: Visit {visit_id} not found for patient {patient_id} — event '{event_type}' not recorded.")
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "description": description,
        }
        visit.setdefault("audit_logs", []).append(event)
        save_data(data)
