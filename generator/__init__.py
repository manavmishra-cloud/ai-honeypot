"""AI-backed content generator for the honeypot ecosystem.

Three-tier generation strategy (auto-detected per call):
  1. Local Ollama (any model installed via `ollama pull`)
  2. Remote Ollama via OLLAMA_URL env var (e.g. SSH tunnel to a GPU host)
  3. Static fallback templates — work on ANY device with no LLM at all

Every generation is cached per (function, args) so attackers see consistent
fake data across endpoints in the same session.
"""
from __future__ import annotations

import json
import logging
from typing import Any

from . import _cache, _fallback, _ollama, _prompts

log = logging.getLogger(__name__)


# ────────── tier helpers ──────────
def _try_ollama_json(prompt: str, timeout: int, expect: type | None = None
                     ) -> dict | list | None:
    """Try Ollama. Return parsed JSON on success, None on any failure.

    If expect=list and we get a dict, try to unwrap a single list-valued key
    (LLMs often wrap lists in {"files": [...]} or {"data": [...]}).
    """
    if not _ollama.is_available():
        return None
    try:
        result = _ollama.chat_json(prompt, system=_prompts.SYSTEM_BASE,
                                   timeout=timeout)
        if expect is list and isinstance(result, dict):
            lists = [v for v in result.values() if isinstance(v, list)]
            if len(lists) == 1:
                return lists[0]
        return result
    except Exception as e:
        log.warning("Ollama call failed (%s) — falling back to template", e)
        return None


def _try_ollama_text(prompt: str, timeout: int) -> str | None:
    if not _ollama.is_available():
        return None
    try:
        return _ollama.chat(prompt, system=_prompts.SYSTEM_BASE,
                            timeout=timeout)
    except Exception as e:
        log.warning("Ollama call failed (%s) — falling back to template", e)
        return None


def _cached(fn_name: str, args: dict[str, Any], producer):
    hit = _cache.get(fn_name, args)
    if hit is not None:
        return hit
    value = producer()
    _cache.put(fn_name, args, value)
    return value


# ────────── public API ──────────
def generate_employee(seed: str | None = None) -> dict:
    args = {"seed": seed}

    def _produce():
        seed_clause = (
            f"Make this employee specifically themed around: {seed}."
            if seed else "Make this employee unique and varied."
        )
        prompt = _prompts.EMPLOYEE.format(seed_clause=seed_clause)
        result = _try_ollama_json(prompt, timeout=60)
        return result if result else _fallback.employee(seed)

    return _cached("employee", args, _produce)


def generate_credentials(role: str = "user") -> dict:
    args = {"role": role}

    def _produce():
        prompt = _prompts.CREDENTIALS.format(role=role)
        result = _try_ollama_json(prompt, timeout=60)
        return result if result else _fallback.credentials(role)

    return _cached("credentials", args, _produce)


def generate_file_listing(directory: str, count: int = 10) -> list:
    args = {"directory": directory, "count": count}

    def _produce():
        prompt = _prompts.FILE_LISTING.format(directory=directory, count=count)
        result = _try_ollama_json(prompt, timeout=180, expect=list)
        return result if isinstance(result, list) else _fallback.file_listing(directory, count)

    return _cached("file_listing", args, _produce)


def generate_file_content(filename: str) -> str:
    args = {"filename": filename}

    def _produce():
        prompt = _prompts.FILE_CONTENT.format(filename=filename)
        result = _try_ollama_text(prompt, timeout=180)
        return result if result else _fallback.file_content(filename)

    return _cached("file_content", args, _produce)


def generate_chat_log(participants: list[str], turns: int = 6) -> list:
    args = {"participants": tuple(participants), "turns": turns}

    def _produce():
        prompt = _prompts.CHAT_LOG.format(
            participants_csv=", ".join(participants),
            turns=turns,
        )
        result = _try_ollama_json(prompt, timeout=240, expect=list)
        return result if isinstance(result, list) else _fallback.chat_log(participants, turns)

    return _cached("chat_log", args, _produce)


def generate_response(endpoint: str, attacker_input: dict,
                      context: dict | None = None) -> dict:
    args = {
        "endpoint": endpoint,
        "attacker_input": json.dumps(attacker_input, sort_keys=True, default=str),
        "context": json.dumps(context or {}, sort_keys=True, default=str),
    }

    def _produce():
        context_clause = (
            f"Additional context about this endpoint: {json.dumps(context)}"
            if context else "No prior context for this session."
        )
        prompt = _prompts.DYNAMIC_RESPONSE.format(
            endpoint=endpoint,
            payload_json=json.dumps(attacker_input, default=str),
            context_clause=context_clause,
        )
        result = _try_ollama_json(prompt, timeout=180)
        return result if result else _fallback.dynamic_response(
            endpoint, attacker_input, context)

    return _cached("response", args, _produce)


# ────────── introspection ──────────
def engine() -> str:
    """Returns 'ollama:<model>' or 'fallback' depending on what's available."""
    if _ollama.is_available():
        return f"ollama:{_ollama.model()}"
    return "fallback"


def is_ready() -> bool:
    """Always True — fallback works without any LLM."""
    return True


def model_in_use() -> str | None:
    return _ollama.model()


def cache_size() -> int:
    return _cache.size()


def clear_cache() -> None:
    _cache.clear()
