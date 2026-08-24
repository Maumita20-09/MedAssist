#!/usr/bin/env bash

# MedAssist AI — DGX / Server Launcher Script (rundgx.sh)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "         🏥 MedAssist AI DGX Launcher (Linux / Server) 🏥"
echo "===================================================================="
echo ""

# Find Python executable
if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
else
    echo "❌ Error: Python is not installed or not in PATH."
    echo "Please install Python 3.11+ using your package manager."
    exit 1
fi

# Activate Virtual Environment if available
if [ -f "venv/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (venv)..."
    source "venv/bin/activate"
elif [ -f ".venv/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (.venv)..."
    source ".venv/bin/activate"
else
    echo "⚠️  No virtual environment found."
    echo "ℹ️  Running setupdgx.sh automatically to set up environment & Ollama..."
    echo ""
    chmod +x setupdgx.sh 2>/dev/null || true
    bash ./setupdgx.sh
    
    if [ -f "venv/bin/activate" ]; then
        source "venv/bin/activate"
    fi
fi

# Ensure Ollama daemon is running if installed
if command -v ollama >/dev/null 2>&1; then
    if ! curl -s http://localhost:11434/api/version >/dev/null 2>&1; then
        echo "ℹ️  Starting Ollama daemon in background..."
        ollama serve > /dev/null 2>&1 &
        sleep 2
    fi
fi

# Default HOST to 0.0.0.0 for DGX server network accessibility unless overridden
export HOST="${HOST:-0.0.0.0}"

echo "🟢 Launching MedAssist AI Application on HOST=${HOST}..."
echo ""

python run.py
