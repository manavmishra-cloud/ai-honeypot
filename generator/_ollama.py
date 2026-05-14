"""Thin wrapper around Ollama with model auto-detection and JSON-mode safety."""
from __future__ import annotations

import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
PREFERRED = ["llama3", "qwen2.5", "qwen3", "mistral", "phi"]

_MODEL: str | None = None


def _detect_model() -> str | None:
    """Pick the first installed model from PREFERRED, fall back to any installed."""
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if r.status_code != 200:
            return None
        installed = [m["name"] for m in r.json().get("models", [])]
        for pref in PREFERRED:
            for name in installed:
                if pref in name:
                    return name
        return installed[0] if installed else None
    except Exception:
        return None


def model() -> str | None:
    """Lazy detection — cached after first call."""
    global _MODEL
    if _MODEL is None:
        _MODEL = _detect_model()
    return _MODEL


def is_available() -> bool:
    return model() is not None


def chat(prompt: str, *, expect_json: bool = False, timeout: int = 60,
         system: str | None = None) -> str:
    """Single-turn chat. Returns raw text. Raises if Ollama is unreachable."""
    m = model()
    if not m:
        raise RuntimeError(f"No Ollama models available at {OLLAMA_URL}")
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload = {
        "model": m,
        "messages": messages,
        "stream": False,
    }
    if expect_json:
        payload["format"] = "json"
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=timeout)
    r.raise_for_status()
    return r.json()["message"]["content"].strip()


def chat_json(prompt: str, *, timeout: int = 60, system: str | None = None,
              retries: int = 1) -> dict | list:
    """Same as chat() but parses JSON, with one retry on parse failure."""
    for attempt in range(retries + 1):
        text = chat(prompt, expect_json=True, timeout=timeout, system=system)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if attempt == retries:
                raise
            # Retry once with a sharper prompt
            prompt = prompt + "\n\nReply ONLY with valid JSON, no commentary."
    raise RuntimeError("unreachable")
