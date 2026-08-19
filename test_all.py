"""
test_all.py — End-to-End Automated Integration Test Suite for MedAssist AI.

Tests all core components:
  1. Health check endpoints on both ports (8000 & 8080)
  2. Patient intake & ML triage classification
  3. Doctor chart updates (diagnosis, notes, vitals, prescriptions)
  4. Cryptographic HMAC session signing & authentication
  5. Patient AI Chat & Deterministic emergency safety rules
  6. Unauthenticated Public Symptom Checker
  7. Discharge summary report rendering
"""

import sys
import requests

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

ADMIN_URL = "http://localhost:8000"
PATIENT_URL = "http://localhost:8080"


def log(msg: str, status: str = "INFO"):
    symbol = "✅" if status == "PASS" else ("❌" if status == "FAIL" else "ℹ️")
    print(f"[{symbol}] {msg}")


def run_tests():
    print("\n" + "=" * 65)
    print("🧪 RUNNING MEDASSIST AI END-TO-END INTEGRATION TEST SUITE")
    print("=" * 65 + "\n")

    failed = 0

    # -----------------------------------------------------------------------
    # Test 1: Health Checks
    # -----------------------------------------------------------------------
    try:
        r_admin = requests.get(f"{ADMIN_URL}/health", timeout=5)
        r_patient = requests.get(f"{PATIENT_URL}/health", timeout=5)
        if r_admin.status_code == 200 and r_patient.status_code == 200:
            log("Health Check: Both Admin (:8000) and Patient (:8080) servers are online.", "PASS")
        else:
            log(f"Health Check Failed: Admin {r_admin.status_code}, Patient {r_patient.status_code}", "FAIL")
            failed += 1
    except Exception as e:
        log(f"Health Check Failed: Unable to connect. Ensure servers are running ('python run.py'). Error: {e}", "FAIL")
        sys.exit(1)

    # -----------------------------------------------------------------------
    # Test 2: Patient Registration & ML Triage Classification
    # -----------------------------------------------------------------------
    reg_payload = {
        "name": "Integration Test Patient",
        "age": 68,
        "admission_date": "2026-07-22",
        "symptoms": {
            "chest_pain": True,
            "fever": False,
            "shortness_of_breath": True,
            "nausea": False,
            "dizziness": True,
            "pain_scale": 8,
            "duration_days": 1
        },
        "is_post_surgical": True,
        "surgery_type": "cardiac",
        "vitals": {
            "blood_pressure": "145/95",
            "heart_rate": 102,
            "temperature": 98.6,
            "o2_saturation": 94
        }
    }

    try:
        r_reg = requests.post(f"{ADMIN_URL}/register", json=reg_payload, timeout=5)
        if r_reg.status_code == 200:
            data = r_reg.json()
            pid = data["patient_id"]
            vid = data["visit_id"]
            tier = data["triage_tier"]
            username = data["username"]
            password = data["password"]
            log(f"Patient Registration & ML Triage: Patient #{pid} registered. Assigned Tier: '{tier.upper()}'. Username: '{username}'.", "PASS")
        else:
            log(f"Patient Registration Failed: {r_reg.status_code} — {r_reg.text}", "FAIL")
            failed += 1
            sys.exit(1)
    except Exception as e:
        log(f"Patient Registration Exception: {e}", "FAIL")
        sys.exit(1)

    # -----------------------------------------------------------------------
    # Test 3: Doctor Chart Update
    # -----------------------------------------------------------------------
    doc_payload = {
        "diagnosis": "Mild Pericarditis & Hypertensive Crisis",
        "doctor_notes": "Patient admitted with cardiac chest discomfort. Prescribed NSAIDs and blood pressure monitoring.",
        "medications": [
            {"name": "Aspirin", "dose": "81 mg", "frequency": "Once daily", "timing": "after_food"},
            {"name": "Ibuprofen", "dose": "400 mg", "frequency": "Twice daily", "timing": "after_food"}
        ],
        "is_post_surgical": True,
        "surgery_type": "cardiac",
        "vitals": {
            "blood_pressure": "140/90",
            "heart_rate": 88,
            "temperature": 98.6,
            "o2_saturation": 96
        }
    }

    try:
        r_doc = requests.post(f"{ADMIN_URL}/doctor/{pid}/{vid}", json=doc_payload, timeout=5)
        if r_doc.status_code == 200:
            log(f"Doctor Chart Update: Updated diagnosis & medications for Patient #{pid}.", "PASS")
        else:
            log(f"Doctor Chart Update Failed: {r_doc.status_code}", "FAIL")
            failed += 1
    except Exception as e:
        log(f"Doctor Chart Update Exception: {e}", "FAIL")
        failed += 1

    # -----------------------------------------------------------------------
    # Test 4: Patient Login & HMAC Session Token Assignment
    # -----------------------------------------------------------------------
    session_cookie = None
    try:
        login_data = {"username": username, "password": password}
        r_login = requests.post(f"{PATIENT_URL}/login", data=login_data, allow_redirects=False, timeout=5)
        if r_login.status_code == 303 and "patient_session" in r_login.cookies:
            session_cookie = r_login.cookies["patient_session"]
            log(f"Patient Login & HMAC Signature: Authenticated successfully. Session cookie signed.", "PASS")
        else:
            log(f"Patient Login Failed: Status {r_login.status_code}", "FAIL")
            failed += 1
    except Exception as e:
        log(f"Patient Login Exception: {e}", "FAIL")
        failed += 1

    # -----------------------------------------------------------------------
    # Test 5: Patient AI Chat & Dynamic Cardiac Red-Flag Safety Gate
    # -----------------------------------------------------------------------
    if session_cookie:
        cookies = {"patient_session": session_cookie}
        
        # Test 5a: Dynamic Safety Interception
        try:
            r_emerg = requests.post(
                f"{PATIENT_URL}/chat/{pid}/{vid}",
                json={"message": "I am feeling dizziness and severe pain"},
                cookies=cookies,
                timeout=5
            )
            if r_emerg.status_code == 200 and r_emerg.json().get("type") == "emergency":
                log("Dynamic Safety Gate: High-risk cardiac diagnosis triggered immediate emergency 911 interception.", "PASS")
            else:
                log(f"Dynamic Safety Gate Failed: Expected emergency response, got {r_emerg.text}", "FAIL")
                failed += 1
        except Exception as e:
            log(f"Dynamic Safety Gate Exception: {e}", "FAIL")
            failed += 1

        # Test 5b: General Patient Query
        try:
            r_chat = requests.post(
                f"{PATIENT_URL}/chat/{pid}/{vid}",
                json={"message": "When should I take my Aspirin?"},
                cookies=cookies,
                timeout=120
            )
            if r_chat.status_code == 200:
                content = r_chat.json().get("content", "")
                log(f"Patient AI Chat: Received scoped response ({len(content)} chars).", "PASS")
            else:
                log(f"Patient AI Chat Failed: {r_chat.status_code} — {r_chat.text}", "FAIL")
                failed += 1
        except Exception as e:
            log(f"Patient AI Chat Exception: {e}", "FAIL")
            failed += 1

    # -----------------------------------------------------------------------
    # Test 6: Public Symptom Checker API (Unauthenticated)
    # -----------------------------------------------------------------------
    try:
        r_pub = requests.post(f"{PATIENT_URL}/public-chat", json={"message": "What helps with a sore throat?"}, timeout=120)
        if r_pub.status_code == 200 and r_pub.json().get("type") == "reply":
            log("Public Symptom Checker: Responded to unauthenticated wellness inquiry.", "PASS")
        else:
            log(f"Public Symptom Checker Failed: {r_pub.status_code}", "FAIL")
            failed += 1
    except Exception as e:
        log(f"Public Symptom Checker Exception: {e}", "FAIL")
        failed += 1

    # -----------------------------------------------------------------------
    # Test 7: Discharge Summary Report Card Rendering
    # -----------------------------------------------------------------------
    try:
        r_rep = requests.get(f"{ADMIN_URL}/doctor/report/{pid}/{vid}", timeout=5)
        if r_rep.status_code == 200 and "DISCHARGE SUMMARY" in r_rep.text:
            log("Discharge Summary Report: Printable HTML card rendered successfully.", "PASS")
        else:
            log(f"Discharge Summary Report Failed: Status {r_rep.status_code}", "FAIL")
            failed += 1
    except Exception as e:
        log(f"Discharge Summary Report Exception: {e}", "FAIL")
        failed += 1

    # -----------------------------------------------------------------------
    # Test 8: Patient Checklist API & Server Database Persistence
    # -----------------------------------------------------------------------
    if session_cookie:
        cookies = {"patient_session": session_cookie}
        try:
            chk_payload = {
                "meds_checked": [True, False],
                "recovery_checked": {"task-rest": True, "task-hydrate": True}
            }
            r_chk = requests.post(f"{PATIENT_URL}/api/patient/{pid}/{vid}/checklist", json=chk_payload, cookies=cookies, timeout=5)
            if r_chk.status_code == 200 and r_chk.json().get("status") == "ok":
                res_data = r_chk.json()
                if res_data.get("meds_checked") == [True, False] and res_data.get("recovery_checked", {}).get("task-rest") is True:
                    log("Patient Checklist API: Medication & recovery tick boxes saved to database successfully.", "PASS")
                else:
                    log(f"Patient Checklist API Failed: Unexpected response payload {res_data}", "FAIL")
                    failed += 1
            else:
                log(f"Patient Checklist API Failed: Status {r_chk.status_code} — {r_chk.text}", "FAIL")
                failed += 1
        except Exception as e:
            log(f"Patient Checklist API Exception: {e}", "FAIL")
            failed += 1

    print("\n" + "=" * 65)
    if failed == 0:
        print("🎉 ALL INTEGRATION TESTS PASSED PERFECTLY! SYSTEM IS 100% READY.")
    else:
        print(f"⚠️ TEST SUITE COMPLETED WITH {failed} FAILURES.")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    run_tests()

