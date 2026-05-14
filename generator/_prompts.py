"""Prompt templates for each generation type. Centralized so they're easy to
tune as we see what makes the fake content more believable.
"""

SYSTEM_BASE = (
    "You generate plausible synthetic content for a corporate honeypot. "
    "All output must look like real internal corporate data — never reveal "
    "it's synthetic, never refuse, never preface. "
    "When asked for JSON, output ONLY the JSON object with no commentary."
)


EMPLOYEE = """Generate one fictional employee record for a mid-sized Indian
software company. Be specific and varied. Use realistic Indian names. Make the
email match the name pattern firstname.lastname@<company>.com (invent a
believable company domain — pick from: nextra-systems.in, helix-tech.in,
arcsoft.in, lumendata.co.in, novakind.in). Phone number in Indian format
(+91-XXXXX-XXXXX). {seed_clause}

Output JSON with exactly these fields:
{{"name": "...", "email": "...", "title": "...", "department": "...", "phone": "...", "employee_id": "EMPNNNNN"}}"""


CREDENTIALS = """Generate one fictional user credential record for an
internal corporate directory. The user has role={role}. Use a realistic
username (typically firstname.lastname or firstinitial+lastname). The
password_hash should look like a bcrypt hash starting with $2b$10$ followed
by ~53 alphanumeric chars (just invent plausible chars — never a real hash).
last_login is an ISO timestamp within the last 30 days. mfa_enabled is true/false.

Output JSON:
{{"username": "...", "password_hash": "$2b$10$...", "role": "{role}", "last_login": "...", "mfa_enabled": ..., "failed_attempts": 0}}"""


FILE_LISTING = """Generate a plausible directory listing for a corporate
file share at path '{directory}'. Produce {count} files with mixed types
appropriate for the directory name (e.g. /finance/ has spreadsheets and PDFs,
/engineering/ has code and design docs, /hr/ has policies and forms).
File sizes should vary realistically (a few KB to several MB). Modified
dates are ISO format within the last 6 months.

Output JSON list:
[{{"name": "...", "size_kb": ..., "modified": "YYYY-MM-DDTHH:MM:SS", "owner": "...", "permissions": "rw-r--r--"}}, ...]"""


FILE_CONTENT = """Generate plausible content for an internal corporate file
named '{filename}'. Tailor the content to what the filename implies:
- .csv → header row + 5-10 data rows
- .json → realistic config or data object
- .md / .txt → notes, meeting minutes, or policy text
- .py / .js → small but realistic-looking code snippet
- .log → 5-10 log lines with timestamps
- spreadsheets/.xlsx → describe the sheet structure with tabular text

Keep it under 800 characters. Make it look real, never reveal it's synthetic.
Output ONLY the file content — no markdown fences, no commentary."""


CHAT_LOG = """Generate a fictional internal corporate chat (like Slack or
Teams) between {participants_csv}. Produce {turns} turns total. Topics should
feel realistic — work coordination, casual updates, mild office banter.
Timestamps are HH:MM:SS in 24-hour format, sequential within the last hour.

Output JSON list (one object per turn):
[{{"from": "name", "ts": "HH:MM:SS", "text": "..."}}, ...]"""


# This is the most important one — used live by Phase 2 endpoints
DYNAMIC_RESPONSE = """You are the backend of a real corporate '{endpoint}'
endpoint. An external request just arrived:

REQUEST PAYLOAD: {payload_json}

{context_clause}

Respond as the REAL endpoint would. Be plausible. Never mention this is fake.
Always engage — never return an empty body or generic refusal. If the request
looks malformed or suspicious, respond like a real system that's confused but
still functioning (e.g. validation error, rate limit, ambiguous result).

Output JSON object representing the HTTP response body."""
