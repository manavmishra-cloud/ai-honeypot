"""Run with `python -m generator` from the project root to see one example
of each generation type. Useful for eyeballing plausibility.
"""
from __future__ import annotations

import json

from . import (
    cache_size,
    generate_chat_log,
    generate_credentials,
    generate_employee,
    generate_file_content,
    generate_file_listing,
    generate_response,
    is_ready,
    model_in_use,
)


def section(title: str) -> None:
    line = "─" * 70
    print(f"\n{line}\n  {title}\n{line}")


def main() -> int:
    from . import engine
    print(f"✓ Engine: {engine()}")
    if model_in_use() is None:
        print("  (no Ollama detected — outputs come from static fallback templates,")
        print("   which still work but are less varied than LLM-generated)")
    print(f"  To use a remote Ollama: set OLLAMA_URL=http://host:11434 in .env")

    section("EMPLOYEE")
    print(json.dumps(generate_employee(), indent=2))

    section("CREDENTIALS (role=admin)")
    print(json.dumps(generate_credentials(role="admin"), indent=2))

    section("FILE LISTING (/finance/)")
    print(json.dumps(generate_file_listing("/finance/", count=5), indent=2))

    section("FILE CONTENT (Q3-revenue-summary.csv)")
    print(generate_file_content("Q3-revenue-summary.csv"))

    section("CHAT LOG (Manav, Hitesh, Priya)")
    print(json.dumps(generate_chat_log(["Manav", "Hitesh", "Priya"], turns=4), indent=2))

    section("DYNAMIC RESPONSE (/login with bad creds)")
    print(json.dumps(generate_response(
        endpoint="login",
        attacker_input={"username": "admin", "password": "admin123"},
    ), indent=2))

    print(f"\n✓ Cache holds {cache_size()} entries (each generation cached for session consistency)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
