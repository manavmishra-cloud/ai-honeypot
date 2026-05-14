# Architecture

## Components

### 1. LLM Content Generator (`generator/`)

A Python module wrapping Ollama calls. Exposes functions like:

- `generate_employee()` → returns `{"name": "...", "email": "...", "title": "...", "phone": "..."}`
- `generate_credentials()` → returns `{"username": "...", "password_hash": "...", "role": "..."}`
- `generate_file_listing(directory)` → returns a list of fake filenames + metadata
- `generate_file_content(filename)` → returns plausible content for the named file
- `generate_chat_log(participants)` → returns a fake internal chat transcript
- `generate_response(endpoint, attacker_input)` → dynamic response to whatever the attacker sent

Internal cache keeps generated content consistent across an attacker's session (so the same "John Doe" stays John Doe).

### 2. Honeypot Server (`honeypot/`)

FastAPI app. Each endpoint pretends to be a different corporate system:

| Endpoint | Pretends to be |
|---|---|
| `/login` | Corporate SSO portal |
| `/api/users` | Employee directory API |
| `/admin` | Admin dashboard |
| `/db/query` | Internal SQL interface |
| `/files/*` | Document repository |
| `/chat/recent` | Internal chat archive |

Behavior:
- All requests pass through a middleware that logs everything
- Responses come from the generator
- Always returns something plausible — never 404, never empty

### 3. Forensic Logger (`honeypot/logger.py`)

For every request, captures:
- Timestamp (ns precision)
- Source IP, port, user-agent, headers
- Full request body
- Endpoint hit
- Response served
- Generator parameters used

Stored as JSON Lines (append-only) AND inserted into SQLite for querying.

### 4. Attacker Simulator (`attacker_sim/`)

A separate script that simulates common attack patterns against our local honeypot:
- Brute-force login attempts
- SQL injection probes
- Directory traversal
- Recon scanning (hitting many endpoints)
- Credential reuse across endpoints

Used to validate the honeypot is logging and responding correctly. Also generates demo data for the dashboard.

### 5. Analysis Dashboard (`dashboard/`)

Streamlit app reading from the SQLite log:
- Attack timeline (when did things happen)
- Endpoint heat map (which fake services attract attackers)
- Source IP analysis
- Payload patterns
- LLM-generated incident summary ("This session looks like reconnaissance followed by brute-force credential stuffing")

## Data flow per interaction

```
1. Attacker → POST /login {"username":"admin","password":"admin"}
                ↓
2. FastAPI middleware logs the raw request
                ↓
3. Endpoint handler calls generator.generate_response("login", payload)
                ↓
4. Generator calls Ollama: "An attacker tried logging in with admin/admin against a corporate
   portal. Respond as if you are the real portal — generate plausible login response."
                ↓
5. Ollama returns: '{"status":"error","message":"Account locked after 3 failed attempts"}'
                ↓
6. Response sent to attacker. Full interaction logged with both request and response.
                ↓
7. Dashboard reads logs, displays patterns, runs LLM analysis on attacker sessions.
```

## Design principles

1. **Never reject — always engage.** Even a malformed request gets a plausible response. Real systems return obvious errors; we always continue the conversation to maximize attacker time wasted.
2. **Session consistency.** An attacker who finds "John Doe" in `/api/users` should be able to query `/api/users/john.doe` and get consistent data.
3. **Plausible imperfection.** Real systems have rate limits, occasional slow responses, typos in error messages. We mimic these.
4. **Full audit trail.** Every byte exchanged is captured for later analysis.

## What we are NOT building (deliberately)

- Real internet exposure (legal/safety risk)
- Real persistence/backdoors that an attacker could use (would make us complicit)
- Auto-attribution (linking IPs to real attackers — privacy risk)
- Real malware sandboxing (separate research area)

These are intentional safety boundaries.
