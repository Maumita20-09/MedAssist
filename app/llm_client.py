"""
llm_client.py — HTTP client for the locally running Ollama instance.

This module ONLY sends HTTP requests to http://localhost:11434/api/chat.
It never spawns, starts, stops, or monitors the Ollama process.
If the connection fails the caller receives a descriptive error — Ollama must
be started manually in a separate terminal.
"""

from __future__ import annotations
import requests

_OLLAMA_URL = "http://localhost:11434/api/chat"
_MODEL_NAME = "llama3.2"
_TIMEOUT_SECONDS = 120  # generous timeout for local inference


def _call_ollama(messages: list[dict]) -> str:
    """Internal helper: POST a messages list to Ollama and return the reply text.

    Parameters
    ----------
    messages : list of dicts
        Each dict must have 'role' and 'content' keys.  The first entry is
        typically the system prompt (role='system').

    Returns
    -------
    str
        The model's text reply.

    Raises
    ------
    RuntimeError
        If Ollama is unreachable, times out, or returns an unexpected response.
    """
    payload = {
        "model": _MODEL_NAME,
        "messages": messages,
        "stream": False,
    }

    try:
        response = requests.post(_OLLAMA_URL, json=payload, timeout=_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Cannot reach Ollama at http://localhost:11434. "
            "Please start Ollama manually in a separate terminal: 'ollama serve'. "
            "This application will never attempt to start Ollama automatically."
        )
    except requests.exceptions.Timeout:
        raise RuntimeError(
            "Ollama request timed out after "
            f"{_TIMEOUT_SECONDS}s. The model may still be loading. Try again shortly."
        )
    except requests.exceptions.HTTPError as exc:
        raise RuntimeError(f"Ollama returned an HTTP error: {exc}")

    try:
        data = response.json()
        return data["message"]["content"]
    except (KeyError, ValueError) as exc:
        raise RuntimeError(
            f"Unexpected response shape from Ollama: {exc}. Raw: {response.text[:500]}"
        )


def get_llm_chat_response(messages: list[dict]) -> str:
    """Send a list of messages (system prompt + conversation history) to Ollama.

    Parameters
    ----------
    messages : list of dicts
        Each dict must have 'role' and 'content' keys.

    Returns
    -------
    str
        The model's text reply.

    Raises
    ------
    RuntimeError
        If Ollama is unreachable or returns an unexpected response structure.
    """
    return _call_ollama(messages)
