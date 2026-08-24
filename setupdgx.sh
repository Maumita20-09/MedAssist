#!/usr/bin/env bash

# MedAssist AI — Full DGX / Linux Automated Setup Script (setupdgx.sh)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "   🏥 MedAssist AI Complete DGX & Linux Setup (Python + Ollama) 🏥"
echo "===================================================================="
echo ""

# 1. Find Python executable
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "❌ Error: Python is not installed or not in PATH."
    echo "Please install Python 3.11+ using your package manager."
    exit 1
fi

# 2. Create virtual environment
if [ ! -d "venv" ]; then
    echo "ℹ️  Creating Python virtual environment (venv)..."
    $PYTHON_CMD -m venv venv
    echo "✅ Virtual environment created."
else
    echo "ℹ️  Virtual environment (venv) already exists."
fi

# Activate virtual environment
if [ -f "venv/bin/activate" ]; then
    source "venv/bin/activate"
fi

# 3. Upgrade pip and install dependencies
echo ""
echo "ℹ️  Installing required dependencies from requirements.txt..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 4. Train ML Triage Model if missing
echo ""
echo "ℹ️  Verifying Triage ML model..."
if [ ! -f "ml/triage_model.joblib" ]; then
    echo "⚡ Training ML Triage model..."
    python ml/train_triage_model.py
    echo "✅ ML Model trained successfully."
else
    echo "✅ ML model already exists."
fi

# 5. Check and install Ollama for LLM Inference
echo ""
echo "===================================================================="
echo "🤖 Checking Ollama & LLM Model Setup..."
echo "===================================================================="

if ! command -v ollama >/dev/null 2>&1; then
    echo "⚠️  Ollama is not installed on this system."
    echo "ℹ️  Installing Ollama automatically..."
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL https://ollama.com/install.sh | sh
        echo "✅ Ollama installed successfully!"
    else
        echo "❌ Error: 'curl' is required to install Ollama. Please install curl or install Ollama manually from https://ollama.com"
        exit 1
    fi
else
    echo "✅ Ollama is already installed."
fi

# 6. Check if Ollama daemon is running, start if needed
if command -v ollama >/dev/null 2>&1; then
    if ! curl -s http://localhost:11434/api/version >/dev/null 2>&1; then
        echo "ℹ️  Starting Ollama daemon in background..."
        ollama serve > /dev/null 2>&1 &
        sleep 3
    fi

    # 7. Pull llama3.2 model
    echo "ℹ️  Pulling 'llama3.2' model into Ollama..."
    ollama pull llama3.2
    echo "✅ Ollama 'llama3.2' model is ready!"
fi

echo ""
echo "===================================================================="
echo "✅ MedAssist AI DGX Setup Completed Successfully!"
echo "===================================================================="
echo "To launch the system on your DGX instance:"
echo "  • Standard run:    ./rundgx.sh"
echo "===================================================================="
echo ""
