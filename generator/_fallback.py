"""Static template-based generation used when no LLM is available.

These give us a "works on any device" guarantee. The outputs are less varied
than LLM-generated, but the structure and plausibility hold up well enough to
demonstrate the honeypot concept.
"""
from __future__ import annotations

import hashlib
import random
from datetime import datetime, timedelta

# ────────── stock data pools ──────────
FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Reyansh", "Sai", "Krishna",
    "Manav", "Hitesh", "Priya", "Ananya", "Kavya", "Aanya", "Saanvi", "Riya",
    "Pranav", "Ishaan", "Atharv", "Aryan", "Devansh", "Kabir", "Yash", "Rohan",
    "Tara", "Diya", "Pari", "Mira", "Aditi", "Nisha", "Sneha", "Pooja",
]
LAST_NAMES = [
    "Sharma", "Verma", "Kumar", "Singh", "Patel", "Gupta", "Mehta", "Joshi",
    "Reddy", "Iyer", "Nair", "Mishra", "Pandey", "Shah", "Agarwal", "Bose",
    "Chopra", "Kapoor", "Khanna", "Malhotra", "Banerjee", "Mukherjee", "Pillai",
]
DEPARTMENTS = ["Engineering", "Finance", "Marketing", "Sales", "HR",
               "Operations", "IT Security", "Customer Success", "Product",
               "Data Science", "Mobile Development", "Cloud Infrastructure"]
TITLES = ["Software Engineer", "Senior Software Engineer", "Engineering Manager",
          "Director", "VP", "Analyst", "Senior Analyst", "Associate",
          "Senior Associate", "Lead", "Principal", "Staff Engineer", "Intern"]
DOMAINS = ["nextra-systems.in", "helix-tech.in", "arcsoft.in",
           "lumendata.co.in", "novakind.in", "stratos.in"]


def _seeded_random(key: str) -> random.Random:
    """Deterministic randomness keyed by a string. Same input → same output."""
    seed = int(hashlib.sha256(key.encode()).hexdigest()[:16], 16)
    return random.Random(seed)


def employee(seed: str | None = None) -> dict:
    r = _seeded_random(seed or str(random.random()))
    first = r.choice(FIRST_NAMES)
    last = r.choice(LAST_NAMES)
    domain = r.choice(DOMAINS)
    dept = r.choice(DEPARTMENTS)
    title = r.choice(TITLES)
    return {
        "name": f"{first} {last}",
        "email": f"{first.lower()}.{last.lower()}@{domain}",
        "title": title,
        "department": dept,
        "phone": f"+91-{r.randint(70000, 99999)}-{r.randint(10000, 99999)}",
        "employee_id": f"EMP{r.randint(10000, 99999)}",
    }


def credentials(role: str = "user") -> dict:
    r = _seeded_random(role + str(random.random()))
    first = r.choice(FIRST_NAMES).lower()
    last = r.choice(LAST_NAMES).lower()
    # bcrypt-style hash (literally random chars, not a real hash)
    chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789./"
    hash_part = "".join(r.choice(chars) for _ in range(53))
    last_login = (datetime.now() - timedelta(days=r.randint(0, 30),
                                              hours=r.randint(0, 23))).isoformat()
    return {
        "username": f"{first}.{last}",
        "password_hash": f"$2b$10${hash_part}",
        "role": role,
        "last_login": last_login,
        "mfa_enabled": r.random() > 0.4,
        "failed_attempts": r.choice([0, 0, 0, 1, 2]),
    }


def file_listing(directory: str, count: int = 10) -> list:
    r = _seeded_random(directory + str(count))
    extensions_by_dir = {
        "finance": [".xlsx", ".csv", ".pdf"],
        "engineering": [".py", ".md", ".json", ".yml"],
        "hr": [".pdf", ".docx", ".xlsx"],
        "marketing": [".pdf", ".pptx", ".png"],
        "default": [".txt", ".pdf", ".docx", ".xlsx"],
    }
    dir_key = next((k for k in extensions_by_dir if k in directory.lower()),
                   "default")
    exts = extensions_by_dir[dir_key]
    names_by_type = {
        ".xlsx": ["Q1_report", "annual_budget", "headcount", "expenses_2026"],
        ".csv":  ["transactions", "metrics", "user_export", "sales_data"],
        ".pdf":  ["policy_v2", "contract", "presentation", "report"],
        ".py":   ["main", "config", "utils", "deploy"],
        ".md":   ["README", "ARCHITECTURE", "CHANGELOG", "ROADMAP"],
        ".json": ["config", "manifest", "secrets", "settings"],
        ".yml":  ["docker-compose", "ci", "deploy", "config"],
        ".docx": ["meeting_notes", "proposal", "review", "memo"],
        ".pptx": ["pitch_deck", "review", "all_hands", "strategy"],
        ".png":  ["logo", "banner", "diagram", "screenshot"],
        ".txt":  ["notes", "todo", "scratch", "draft"],
    }
    files = []
    for _ in range(count):
        ext = r.choice(exts)
        base = r.choice(names_by_type.get(ext, ["file"]))
        suffix = r.choice(["", f"_v{r.randint(1,9)}", f"_{r.randint(2024,2026)}",
                           f"_final", f"_draft"])
        modified = (datetime.now() - timedelta(days=r.randint(0, 180),
                                                hours=r.randint(0, 23))).isoformat()
        files.append({
            "name": f"{base}{suffix}{ext}",
            "size_kb": r.randint(5, 8000),
            "modified": modified,
            "owner": r.choice(FIRST_NAMES).lower() + "." + r.choice(LAST_NAMES).lower(),
            "permissions": r.choice(["rw-r--r--", "rw-rw-r--", "rwxr-xr-x"]),
        })
    return files


def file_content(filename: str) -> str:
    r = _seeded_random(filename)
    fl = filename.lower()
    if fl.endswith(".csv"):
        return ("date,user_id,amount,status\n"
                + "\n".join(f"2026-0{r.randint(1,5)}-{r.randint(1,28):02d},"
                            f"USR{r.randint(1000,9999)},"
                            f"{r.randint(100, 50000)},"
                            f"{r.choice(['paid','pending','failed'])}"
                            for _ in range(8)))
    if fl.endswith(".json"):
        return ('{\n'
                f'  "version": "{r.randint(1,9)}.{r.randint(0,99)}",\n'
                f'  "env": "{r.choice(["prod","staging","dev"])}",\n'
                f'  "db_host": "internal-db-{r.randint(1,9)}.{r.choice(DOMAINS)}",\n'
                f'  "api_key": "ak_{r.randint(10**15, 10**16)}",\n'
                '  "features": ["alpha", "beta", "rollout-2026"]\n'
                '}')
    if fl.endswith((".md", ".txt")):
        return (f"# {filename.replace('_', ' ').replace('-', ' ').title()}\n\n"
                f"Updated {datetime.now().date()}\n\n"
                f"This document covers the {r.choice(['Q1','Q2','Q3','Q4'])} "
                f"{r.choice(['initiative','rollout','review','planning'])} "
                f"led by {r.choice(FIRST_NAMES)} {r.choice(LAST_NAMES)}.\n\n"
                f"Key actions:\n- Review {r.choice(['metrics','outcomes','scope'])}\n"
                f"- Sync with {r.choice(['vendor','client','team'])}\n"
                f"- Submit final {r.choice(['report','approval','release'])}")
    if fl.endswith(".log"):
        return "\n".join(
            f"2026-05-{r.randint(1,13):02d} {r.randint(0,23):02d}:{r.randint(0,59):02d}:{r.randint(0,59):02d} "
            f"[{r.choice(['INFO','WARN','ERROR'])}] "
            f"{r.choice(['User','Job','Cron','Worker'])} "
            f"{r.choice(['completed','started','failed','queued'])} task #{r.randint(1000,99999)}"
            for _ in range(8))
    # Generic fallback
    return (f"Internal document: {filename}\n\n"
            f"This file contains confidential business information related to "
            f"{r.choice(['operations','strategy','client engagement','product roadmap'])}. "
            f"Access restricted to authorized personnel.")


def chat_log(participants: list[str], turns: int = 6) -> list:
    r = _seeded_random(",".join(participants) + str(turns))
    messages_pool = [
        "can someone review the PR?", "did the deploy go through?",
        "stand-up in 5", "approved", "lgtm", "moved to staging",
        "found a bug in the auth flow", "thanks!", "back in 10",
        "blocked on the database migration", "client call moved to 3pm",
        "anyone seen the latest metrics?", "fixing the build now",
        "lunch?", "headed out for the day, ping if urgent",
        "merging now", "looks good", "need approval on the budget request",
    ]
    now = datetime.now()
    log = []
    for i in range(turns):
        speaker = r.choice(participants)
        ts = (now - timedelta(minutes=(turns - i) * r.randint(1, 5))).strftime("%H:%M:%S")
        log.append({"from": speaker, "ts": ts, "text": r.choice(messages_pool)})
    return log


def dynamic_response(endpoint: str, attacker_input: dict,
                     context: dict | None = None) -> dict:
    """Plausible-looking response based on endpoint heuristics."""
    r = _seeded_random(endpoint + str(attacker_input))
    ep = endpoint.lower()
    if "login" in ep or "auth" in ep:
        # Mix of error responses to look real
        responses = [
            {"status": "error", "code": "INVALID_CREDENTIALS",
             "message": "Username or password incorrect", "remaining_attempts": r.randint(1, 4)},
            {"status": "error", "code": "ACCOUNT_LOCKED",
             "message": "Account locked due to too many failed attempts. Contact admin."},
            {"status": "error", "code": "MFA_REQUIRED",
             "message": "Multi-factor authentication required",
             "mfa_token": f"mfa_{r.randint(10**10, 10**11)}"},
        ]
        return r.choice(responses)
    if "user" in ep:
        return {"data": [employee() for _ in range(3)],
                "total": r.randint(50, 500), "page": 1}
    if "admin" in ep:
        return {"status": "forbidden",
                "message": "Access denied. Admin privileges required."}
    if "db" in ep or "query" in ep:
        return {"status": "error", "code": "SYNTAX_ERROR",
                "message": "SQL syntax error near token at position " + str(r.randint(1, 50))}
    if "file" in ep:
        return {"files": file_listing("/", count=5), "more": True}
    return {"status": "ok", "received": True,
            "request_id": f"req_{r.randint(10**10, 10**11)}"}
