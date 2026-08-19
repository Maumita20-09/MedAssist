#!/usr/bin/env bash

# MedAssist AI Environment Setup Script for macOS and Linux

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "        🛠️ MedAssist AI Environment Setup (macOS / Linux) 🛠️"
echo "===================================================================="
echo ""

# Find Python executable
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "❌ Error: Python is not installed or not in PATH."
    echo "Please install Python 3.11+ from https://www.python.org/"
    exit 1
fi

# Create virtual environment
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

# Upgrade pip and install dependencies
echo ""
echo "ℹ️  Installing required dependencies from requirements.txt..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# Train ML Triage Model if missing
echo ""
echo "ℹ️  Verifying Triage ML model..."
if [ ! -f "ml/triage_model.joblib" ]; then
    echo "⚡ Training ML Triage model..."
    python ml/train_triage_model.py
    echo "✅ ML Model trained successfully."
else
    echo "✅ ML model already exists."
fi

echo ""
echo "===================================================================="
echo "✅ Setup Completed Successfully!"
echo "You can now launch MedAssist AI using: ./run.sh"
echo "===================================================================="
echo ""
