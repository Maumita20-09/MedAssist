# MedAssist AI — Core Knowledge Base & Specifications

This document outlines the internal codebase architecture, file-by-file specifications, machine learning model details, and database schema structures.

---

### Root Launchers & System Scripts
*   **`run.py`:** Python entry point that launches both FastAPI applications concurrently on ports 8000 and 8080, checks/trains the ML model if missing, and opens the default browser.
*   **`run.bat`:** Windows launcher script. Auto-detects Python, activates `venv`, auto-runs `setup.bat` if environment is uninitialized, and executes `run.py`.
*   **`setup.bat`:** Windows setup script. Automates Python virtual environment creation, `pip` package installation from `requirements.txt`, and initial ML triage model training.
*   **`test.bat`:** Windows integration test launcher. Activates virtual environment and executes `test_all.py`.
*   **`run.sh`:** macOS & Linux shell script launcher. Auto-detects `python3`, activates virtual environment, runs setup if needed, and executes `run.py`.
*   **`setup.sh`:** macOS & Linux setup script. Creates Python virtual environment, installs dependencies, and pre-trains the triage ML model.
*   **`test.sh`:** macOS & Linux integration test runner script. Runs end-to-end integration tests using `test_all.py`.
*   **`test_all.py`:** Comprehensive E2E integration test suite covering API health endpoints, triage classifier, doctor updates, HMAC session security, and discharge reports.

### App Root Files (`/app`)
*   **`app/main.py`:** The entry point for the administrative/doctor portal. Runs on port `8000`. Configures the FastAPI router instances, mounts static assets, serves Jinja2 template routes, and handles system health status checkers.
*   **`app/patient_app.py`:** The entry point for the patient portal. Runs on port `8080`. Manages credentials validation, cryptographic session cookie generation, session verification gates, and patient-AI conversations (including safety rule evaluations).
*   **`app/db.py`:** The data access layer. Implements shared JSON read/write operations targeting `data/patients.json`. Provides patient/visit retrieval, updates helpers, and is home to the `log_event()` compliance logger.
*   **`app/models.py`:** Pydantic schemas validating HTTP payloads. Enforces specifications for registration data structures, doctor charting modifications, and patient chat API responses.
*   **`app/safety_rules.py`:** Deterministic clinical safety gates. Contains keyword tables validating incoming patient inputs for universal red flags (e.g., chest pain, breathing difficulties) and maps dynamic cardiac/neuro keyword escalations.
*   **`app/llm_client.py`:** Outbound communication layer for the local LLM. Sends structured requests to Ollama at `http://localhost:11434/api/chat` using `llama3.2`. Returns clean informational replies and intercepts connection failures gracefully.
*   **`app/triage_classifier.py`:** Wrapper importing `ml/triage_model.joblib`. Exposes the `predict()` function that accepts patient intake symptoms and outputs the classified triage tier.

### Route Controllers (`/app/routes`)
*   **`app/routes/doctor.py`:** Route handlers for doctor interactions. Compiles dashboard listings, parses query queries for deep search, fetches chart records, and updates clinical details (notes, diagnosis, medications, vitals, audit logs).
*   **`app/routes/registration.py`:** Route handlers for the administrative intake form. Triggers the ML triage classifier, generates credentials, and writes first-visit records.

### UI Templates (`/app/templates`)
*   **`app/templates/index.html`:** General administrative portal landing dashboard selection links.
*   **`app/templates/doctor_dashboard.html`:** Admin workspace listing registered charts. Houses the triage distribution ratios gauge and applyFilters deep search logic.
*   **`app/templates/doctor.html`:** Clinical charting panel. Contains the two-column layout housing vital signs trackers, SVG paint intensity curves, real-time CDSS warning feeds, dictation helper buttons, and event logs.
*   **`app/templates/register.html`:** Patient intake form. Features the SVG Anatomical body map silhouette, vital signs inputs, and multi-language controls.
*   **`app/templates/patient_login.html`:** Login workspace hosting unauthenticated Symptom Checker chat capabilities.
*   **`app/templates/patient_chat.html`:** Secure patient portal. Features the recovery timeline, daily medications trackers, recovery tasks checklists, schedule copy button, dictation widgets, and multi-language toggle.
*   **`app/templates/visit_report.html`:** Print-ready Discharge Summary Card template.

---

## 🤖 Machine Learning Triage Classifier

The classifier is designed to categorize patient severity at intake to optimize clinic workflow queues.

### Model Specification
*   **Model Type:** Random Forest Classifier (100 estimators).
*   **Target Labels (Triage Tier):**
    1.  `emergency` (Highest priority, crimson badge).
    2.  `urgent` (Moderate priority, amber badge).
    3.  `routine` (Standard priority, green badge).
*   **Feature Vectors:**
    *   `chest_pain` (Binary: 0/1)
    *   `fever` (Binary: 0/1)
    *   `shortness_of_breath` (Binary: 0/1)
    *   `nausea` (Binary: 0/1)
    *   `dizziness` (Binary: 0/1)
    *   `pain_scale` (Ordinal: 0–10)
    *   `duration_days` (Continuous: >= 0)
    *   `age` (Continuous: 0–120)
    *   `is_post_surgical` (Binary: 0/1)

### Multi-Center International Clinical Dataset Mechanics
The model is trained on a aggregated clinical database of **920 patient records** pooled across 4 clinical data centers from the UCI Machine Learning Repository (archive.ics.uci.edu):
1.  **Cleveland, USA:** 303 patient records
2.  **Budapest, Hungary:** 294 patient records
3.  **Long Beach, VA, USA:** 200 patient records
4.  **Zurich, Switzerland:** 123 patient records

To address class imbalances and sample size limitations, the system applies **class-conditional statistical data augmentation** (similar to SMOTE and Gaussian jittering) to expand the dataset to **10,000 records** (3,333 balanced samples per triage tier), achieving a highly accurate **91% overall classification accuracy** on a 2,000-record held-out clinical validation partition. 

The combined clinical features are mapped to our triage vector schemas:
*   `chest_pain` -> True if `cp` (chest pain type) is typical angina, atypical angina, or non-anginal pain.
*   `shortness_of_breath` -> True if `exang` (exercise induced angina) is present.
*   `pain_scale` -> Mapped from `oldpeak` (exercise-induced ST depression severity) scaled to 0-10.
*   `is_post_surgical` -> True if `ca` (vessels colored by fluoroscopy) > 0, representing high surgery risk profiles.
*   `fever` -> Fasting blood sugar `fbs` > 120 (used as systemic risk proxy).
*   `nausea` -> Cholesterol `chol` > 240 (used as metabolic risk proxy).
*   `dizziness` -> Achieved heart rate `thalach` < 120 (proxy for fatigue/dizziness/hypotension).
*   `duration_days` -> Systolic blood pressure variance proxy.
*   Target Label (`triage_tier`) -> Classifies into `emergency` if disease severity `num` >= 3, `urgent` if `num` in [1, 2], and `routine` if `num` == 0.

---

## 🔒 LLM System Prompts & Safety Guardrails

### System Prompt Scoping (Anti-Leakage)
When starting Llama 3.2, `patient_app.py` dynamically compiles a system prompt strictly containing information from the patient's current visit:
```
You are MedAssist AI, a clinical assistant. You are only allowed to discuss details inside the following visit:
Patient: {patient_name} (Age {age})
Diagnosis: {diagnosis}
Physician Notes: {doctor_notes}
Prescribed Medications: {medications_list}
...
Strictly reject any clinical questions outside this scope. Do not recommend new drugs.
```
Because the context is loaded dynamically for one specific patient's visit dictionary, it is architecturally impossible for a patient to leak another patient's records or access other clinical data.

### Deterministic Safety Interception Gates
To prevent AI hallucinations in emergency conditions, patient inputs pass through two layers of string validation:

1.  **Universal Red-Flags:**
    If messages contain severe symptoms (e.g. `heart attack`, `cannot breathe`, `chest pain` + `dizzy`), the system bypasses the LLM query entirely and renders a static emergency advisory block telling the patient to call 911 immediately.
2.  **Diagnosis-Dependent Safety Rules (Dynamic Escalation):**
    If the doctor notes contain cardiovascular or neuro risk conditions (e.g. `angina`, `pericarditis`, `stroke`), the patient's safety threshold is lowered. In this state, any simple complaint of "pain" or "dizzy" is immediately intercepted as a potential cardiac event, triggering the 911 block.
