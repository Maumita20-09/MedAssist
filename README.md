# MedAssist AI — Intelligent Patient Triage & Chart Management System
### 🎓 Advanced Clinical Decision-Support Prototype (College Project)

> [!WARNING]
> **ACADEMIC DISCLAIMER & CLINICAL WARNING**
> This application is built as a **clinical decision-support prototype** for a college project. It is **not** a certified medical device and must **never** be used in real clinical environments. Before any real deployment:
> 1. Full regulatory review (e.g., FDA 510(k), CE marking) is mandatory.
> 2. Clinical triage thresholds and red-flag keywords must be validated by board-certified physicians.
> 3. The machine learning model must be trained on certified, de-identified clinical datasets rather than synthetic training data.
> 4. Full HIPAA, GDPR, and security audits (specifically around session signing and cookie transport) must be performed.

---

## 🏗️ Project Architecture & Network Layout
MedAssist is structured as a dual-portal application separating administrative clinical charting from patient-facing recovering interfaces.

```
       Admin/Doctor Portal (Port 8000)                  Patient Chat Portal (Port 8080)
             [Uvicorn Server]                                  [Uvicorn Server]
                    │                                                 │
  Intake Form ──────┼─► ML Triage Classifier         Login Gate ──────┼─► Cryptographic Signature check
  Dashboard   ──────┼─► Vitals & Search Check        Patient Chat ────┼─► Local Ollama Llama 3.2
  Physician Chart ──┼─► Real-time CDSS Alerts                         │   (via http://localhost:11434)
                    │                                                 │
                    └───────────► Shared JSON Database ◄──────────────┘
                                  (data/patients.json)
```

Both portals run independently and communicate securely through a shared JSON database layer:
*   **Administrative Portal (Port 8000):** Handles patient intake, SVG anatomical selection mapping, machine learning-based triage classification, physician charting, real-time Clinical Decision Support System (CDSS) alerts, deep search, and printable summary generators.
*   **Patient Portal (Port 8080):** Handles cryptographic patient login, 1-click quick demo accounts, secure visit session scoping, daily medication checkers, clinical recovery task lists, plain-text exportable calendars, and local Llama 3.2 chatbot conversations protected by safety red-flag guards.

---

## 🚀 Cross-Platform Quickstart

### 🪟 Windows (Command Prompt / PowerShell)
Double-click **`run.bat`** or run from terminal:
```cmd
run.bat
```
> *Tip: Running `run.bat` automatically creates the virtual environment and installs dependencies if not set up yet.*

### 🍏 macOS & 🐧 Linux (Terminal)
Make the shell script executable and run:
```bash
chmod +x run.sh setup.sh test.sh
./run.sh
```
> *Tip: Running `./run.sh` automatically checks for Python 3, activates/creates the virtual environment, and installs dependencies if needed.*

---

## 🌐 Application Portals

Once running, access the portals at:
- **Admin & Doctor Portal**: [http://localhost:8000](http://localhost:8000)
- **Patient Portal**: [http://localhost:8080](http://localhost:8080)

---

## 🛠️ Installation & Setup Instructions

### Prerequisites
*   **Python:** Version 3.11 or higher installed on your system.
*   **Ollama (Optional, for AI Chatbot):** Installed locally from [ollama.com](https://ollama.com).
    Pull the `llama3.2` model:
    ```bash
    ollama pull llama3.2
    ```

### Detailed Setup Steps

#### Option A: One-Click Automated Setup Scripts
- **Windows:**
  ```cmd
  setup.bat
  ```
- **macOS / Linux:**
  ```bash
  chmod +x setup.sh
  ./setup.sh
  ```

#### Option B: Manual Setup

1.  **Clone / Open Project Directory:**
    ```bash
    cd patient-system
    ```

2.  **Create and Activate Virtual Environment:**
    - **Windows (PowerShell):**
      ```powershell
      python -m venv venv
      .\venv\Scripts\Activate.ps1
      ```
    - **Windows (CMD):**
      ```cmd
      python -m venv venv
      venv\Scripts\activate.bat
      ```
    - **macOS / Linux:**
      ```bash
      python3 -m venv venv
      source venv/bin/activate
      ```

3.  **Install Python Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Launch MedAssist AI:**
    ```bash
    python run.py
    ```
#### DGX Setup
```bash
chmod +x setupdgx.sh rundgx.sh

# Step 1: Run complete setup (installs Ollama, pulls llama3.2, sets up Python & ML)
./setupdgx.sh

# Step 2: Launch application portals
./rundgx.sh
```
---

## 🧪 End-to-End Integration Testing

To execute the automated end-to-end integration test suite:

- **Windows:**
  ```cmd
  test.bat
  ```
- **macOS / Linux:**
  ```bash
  ./test.sh
  ```
- **Manual (Any OS):**
  ```bash
  python test_all.py
  ```

The test suite validates system health endpoints, patient registration, triage classification, physician record updates, cryptographic session security, LLM chat connectivity, and printable discharge reports.

---

## 🌟 Core Clinical & Usability Features

### 1. Cross-Platform Single-Command Application Launcher
- `run.bat` (Windows) and `run.sh` (macOS/Linux) launch both FastAPI applications (`main.py` on port 8000 and `patient_app.py` on port 8080) concurrently.
- Checks Python environment, automatically trains/compresses the ML model if missing, opens the browser to `http://localhost:8000`, and handles graceful `Ctrl+C` termination.

### 2. Universal Navigation Header Across All Pages
- Cohesive top navigation header bar across all 7 pages with quick links:
  - 🏠 **Home** | 📋 **Register Patient** | 👨‍⚕️ **Doctor Dashboard** | 📚 **API Docs** | 💬 **Patient Portal (:8080)**

### 3. ⚡ 1-Click Quick Demo Login Widget
- Patient login page (`http://localhost:8080`) features a 1-click demo login selector powered by `/api/demo-patients` so testers can log into patient accounts instantly without copying credentials.

### 4. 🎙️ Real Web Speech API Voice Dictation
- Native browser speech-to-text integration (`SpeechRecognition` / `webkitSpeechRecognition`) for both Doctor Charting and Patient Chat with automatic fallback to simulated dictation when microphone access is unsupported.

### 5. 🧠 Optimized ML Triage Classifier (< 5 MB)
- RandomForestClassifier trained on 9,999 clinical records aggregated from 4 international repositories (Cleveland, Budapest, Zurich, Long Beach) compressed from **73.4 MB down to 4.15 MB** with **91% overall accuracy**.

### 6. 🧪 Comprehensive Integration Test Suite
- Test scripts (`test.bat`, `test.sh`, `test_all.py`) execute automated end-to-end testing across all modules.
