#!/usr/bin/env bash

# MedAssist AI Integration Test Suite Runner for macOS and Linux

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "===================================================================="
echo "     🧪 MedAssist AI E2E Integration Test Suite (macOS / Linux) 🧪"
echo "===================================================================="
echo ""

if [ -f "venv/bin/activate" ]; then
    echo "ℹ️  Activating virtual environment (venv)..."
    source "venv/bin/activate"
elif [ -f ".venv/bin/activate" ]; then
    source ".venv/bin/activate"
fi

python test_all.py
