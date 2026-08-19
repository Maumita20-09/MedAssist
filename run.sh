#!/usr/bin/env bash

# MedAssist AI Unified Application Launcher for macOS and Linux

set -e

# Change directory to script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "           🏥 MedAssist AI Launcher (macOS / Linux) 🏥"
echo "===================================================================="
echo ""

# Find Python executable
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "❌ Error: Python is not installed or not in PATH."
    echo "Please install Python 3.11+ using your package manager or from https://www.python.org/"
    exit 1
fi

# Activate Virtual Environment if available
if [ -f "venv/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (venv)..."
    source "venv/bin/activate"
elif [ -f ".venv/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (.venv)..."
    source ".venv/bin/activate"
elif [ -f "env/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (env)..."
    source "env/bin/activate"
else
    echo "⚠️  No virtual environment found."
    echo "ℹ️  Running setup.sh automatically to set up environment..."
    echo ""
    chmod +x setup.sh 2>/dev/null || true
    bash ./setup.sh
    
    if [ -f "venv/bin/activate" ]; then
        source "venv/bin/activate"
    fi
fi

echo "🟢 Launching MedAssist AI Application..."
echo ""

python run.py
