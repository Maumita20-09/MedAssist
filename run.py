"""
run.py — MedAssist AI Single-Command Unified Application Launcher.

Launches both FastAPI applications concurrently:
  • Admin & Doctor Portal:  http://localhost:8000
  • Patient & Chat Portal:  http://localhost:8080

Usage:
    python run.py
"""

import os
import sys
import time
import subprocess
import webbrowser
import threading
import uvicorn

# Reconfigure stdout/stderr for Unicode UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

_PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
_MODEL_PATH = os.path.join(_PROJECT_DIR, "ml", "triage_model.joblib")

BANNER = """
====================================================================
               🏥 MedAssist AI — Clinical System 🏥                
====================================================================
  [1] Admin & Doctor Portal  --->  http://localhost:8000
      • Patient Registration : http://localhost:8000/register
      • Doctor Dashboard    : http://localhost:8000/doctor
      • Interactive API Docs: http://localhost:8000/docs

  [2] Patient & Chat Portal  --->  http://localhost:8080
      • Secure Patient Login : http://localhost:8080
      • Symptom Checker Chat : http://localhost:8080 (Tab 2)
====================================================================
  Press Ctrl+C at any time to shut down both servers gracefully.
====================================================================
"""


def check_and_train_model():
    """Verify triage ML model file exists, train if missing."""
    if not os.path.exists(_MODEL_PATH):
        print("⚡ Triage ML model not found. Training model now (takes ~5s)...")
        train_script = os.path.join(_PROJECT_DIR, "ml", "train_triage_model.py")
        subprocess.run([sys.executable, train_script], check=True)
        print("✅ ML Model trained successfully!\n")


def run_admin_server(host: str, port: int):
    """Run Admin/Doctor server."""
    uvicorn.run("app.main:app", host=host, port=port, log_level="warning")


def run_patient_server(host: str, port: int):
    """Run Patient Chat server."""
    uvicorn.run("app.patient_app:patient_app", host=host, port=port, log_level="warning")


def open_browser(host: str, port: int):
    """Open default web browser after a short delay."""
    time.sleep(1.5)
    try:
        url_host = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
        webbrowser.open(f"http://{url_host}:{port}")
    except Exception:
        pass


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    admin_port = int(os.environ.get("PORT", "8000"))
    patient_port = int(os.environ.get("PATIENT_PORT", "8080"))

    print(BANNER)
    check_and_train_model()

    # Start servers in separate threads
    t_admin = threading.Thread(target=run_admin_server, args=(host, admin_port), daemon=True)
    t_patient = threading.Thread(target=run_patient_server, args=(host, patient_port), daemon=True)

    t_admin.start()
    t_patient.start()

    # Open browser automatically
    threading.Thread(target=open_browser, args=(host, admin_port), daemon=True).start()

    url_host = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
    print("🟢 Both MedAssist AI portals are up and running!")
    print(f"   • Admin/Doctor Portal: http://{url_host}:{admin_port}")
    print(f"   • Patient Portal:      http://{url_host}:{patient_port}\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down MedAssist AI servers. Goodbye!")
        sys.exit(0)


if __name__ == "__main__":
    main()
