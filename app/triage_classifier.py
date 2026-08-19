"""
triage_classifier.py — Loads the pre-trained RandomForestClassifier once at
startup and exposes a predict() function used by the registration route.
"""

import os
import joblib
import numpy as np
import warnings
from typing import Literal

# Suppress sklearn feature names warning when passing numpy arrays
warnings.filterwarnings("ignore", category=UserWarning, module="sklearn")

_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "ml", "triage_model.joblib"
)

# Feature names must match exactly what was used during training.
FEATURE_NAMES = [
    "chest_pain",
    "fever",
    "shortness_of_breath",
    "nausea",
    "dizziness",
    "pain_scale",
    "duration_days",
    "age",
    "is_post_surgical",
]

# Loaded once at import time (i.e. at app startup, not per-request).
try:
    _model = joblib.load(_MODEL_PATH)
except FileNotFoundError:
    raise RuntimeError(
        f"Triage model not found at '{_MODEL_PATH}'. "
        "Run  'python ml/train_triage_model.py'  first."
    )


def predict(symptoms_dict: dict) -> Literal["routine", "urgent", "emergency"]:
    """Return a triage tier string for the given symptoms.

    Parameters
    ----------
    symptoms_dict : dict
        Keys that match the feature names used during training.

    Returns
    -------
    str
        One of "routine", "urgent", or "emergency".
    """
    row = [
        float(int(symptoms_dict.get("chest_pain", False))),
        float(int(symptoms_dict.get("fever", False))),
        float(int(symptoms_dict.get("shortness_of_breath", False))),
        float(int(symptoms_dict.get("nausea", False))),
        float(int(symptoms_dict.get("dizziness", False))),
        float(int(symptoms_dict.get("pain_scale", 0))),
        float(int(symptoms_dict.get("duration_days", 0))),
        float(int(symptoms_dict.get("age", 30))),
        float(int(symptoms_dict.get("is_post_surgical", False))),
    ]
    X = np.array([row], dtype=float)
    prediction = _model.predict(X)[0]
    return str(prediction)
