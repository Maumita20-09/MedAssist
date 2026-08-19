"""
safety_rules.py — Hard-coded red-flag / emergency detection layer.

This module runs BEFORE any LLM call.  It uses plain string matching only —
no model inference, no external calls.

IMPORTANT: The keyword list below is illustrative for this prototype.
           It would need clinician review and validation before any real
           clinical deployment.
"""

from __future__ import annotations
import re
from typing import Optional

# ---------------------------------------------------------------------------
# Red-flag keywords that always indicate an emergency, regardless of context.
# ---------------------------------------------------------------------------

_UNIVERSAL_RED_FLAGS: list[str] = [
    "chest pain",
    "chest tightness",
    "can't breathe",
    "cannot breathe",
    "difficulty breathing",
    "shortness of breath",
    "severe bleeding",
    "heavy bleeding",
    "wound reopened",
    "stitches came out",
    "sutures came out",
    "unconscious",
    "unresponsive",
    "fainted",
    "passed out",
    "heart attack",
    "stroke",
    "seizure",
    "coughing blood",
    "vomiting blood",
    "sudden vision loss",
    "paralysis",
    "not breathing",
]

# ---------------------------------------------------------------------------
# Additional flags that trigger emergency only for post-surgical cardiac/neuro
# patients (lower threshold as specified in the requirements).
# These are matched as whole words to avoid false positives like "spain" for
# "pain" or "explain" for "plain".
# ---------------------------------------------------------------------------

_POST_SURGICAL_RED_FLAGS: list[str] = [
    "pain",
    "dizzy",
    "dizziness",
    "numb",
    "numbness",
    "swelling",
    "swollen",
    "tingling",
    "weakness",
    "fever",
    "redness",
    "discharge",
]

# Pre-compile word-boundary patterns for post-surgical flags for efficiency.
_POST_SURGICAL_PATTERNS: list[re.Pattern] = [
    re.compile(r"\b" + re.escape(flag) + r"\b", re.IGNORECASE)
    for flag in _POST_SURGICAL_RED_FLAGS
]


def _is_negated_or_resolved(text: str, start: int, end: int) -> bool:
    """Check if the matched symptom term in *text* is negated or resolved."""
    pre = text[:start]
    post = text[end:].lstrip()

    # Preceding negation: "no pain", "not dizzy", "without any fever", "don't have shortness of breath"
    neg_pattern = r"(?:\b(?:no|not|without|never|zero|free of|hardly any|little to no|dont have|don't have|do not have|did not have|didn't have)(?:\s+(?:any|much|more))?\s*)$"
    if re.search(neg_pattern, pre, re.IGNORECASE):
        return True

    # Following resolution: "pain is gone", "swelling disappeared", "fever resolved"
    res_pattern = r"^(?:(?:is|has|was|is now|has now|have)?\s*(?:completely\s+|mostly\s+|now\s+)?(?:gone|resolved|stopped|disappeared|subsided|cleared|better|fine|normal)\b)"
    if re.search(res_pattern, post, re.IGNORECASE):
        return True

    return False


def check_emergency(message: str, visit: dict) -> Optional[str]:
    """Check *message* for red-flag keywords.

    Parameters
    ----------
    message : str
        The raw patient chat message.
    visit : dict
        The current visit record from data/patients.json.

    Returns
    -------
    str | None
        ``"emergency"`` if an active red flag is detected, otherwise ``None``.
    """
    lowered = message.lower()

    # 1. Universal red flags — multi-word phrases.
    for flag in _UNIVERSAL_RED_FLAGS:
        for match in re.finditer(re.escape(flag), lowered):
            if not _is_negated_or_resolved(lowered, match.start(), match.end()):
                return "emergency"

    # 2. Dynamic Safety Escalation: Check if patient is high-risk post-surgical
    # OR has a high-risk diagnosis (cardiac or neuro terms) in their clinical record.
    is_post_surgical = visit.get("is_post_surgical", False)
    surgery_type = visit.get("surgery_type")
    diagnosis = (visit.get("diagnosis") or "").lower()
    notes = (visit.get("doctor_notes") or "").lower()

    high_risk_terms = (
        "heart", "cardiac", "stroke", "infarction", "angina",
        "pericarditis", "coronary", "brain", "aneurysm", "neuro"
    )

    is_high_risk = (
        (is_post_surgical and surgery_type in ("cardiac", "neuro")) or
        any(term in diagnosis for term in high_risk_terms) or
        any(term in notes for term in high_risk_terms)
    )

    if is_high_risk:
        # Use word-boundary patterns to avoid false positives.
        for pattern in _POST_SURGICAL_PATTERNS:
            for match in pattern.finditer(lowered):
                if not _is_negated_or_resolved(lowered, match.start(), match.end()):
                    return "emergency"

    return None
