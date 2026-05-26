# Devin Orchestrator

Event-driven system that watches GitHub issues tagged `auto-remediate`, spins up a Devin session for each, polls for completion, and posts a PR link back to the issue.

## Architecture

```mermaid
graph TD
    GH[GitHub Issues] -->|issues.opened webhook| ORC[FastAPI Orchestrator :8000]
    ORC -->|POST /sessions| DEVIN[Devin API]
    ORC -->|persist| DB[(SQLite)]
    ORC -->|poll every 60s| DEVIN
    ORC -->|POST comment| GH
    DASH[Streamlit Dashboard :8501] -->|read| DB
```

## Setup

### 1. Configure environment

Add to `.env`:

```
DEVIN_API_KEY=your_devin_api_key
DEVIN_ORG_ID=your_devin_org_id
GITHUB_TOKEN=ghp_your_github_token
GITHUB_REPO=vrnwal/superset
```

`GITHUB_TOKEN` needs `repo` scope to post comments.

### 2. Start services

```bash
docker-compose up --build
```

- Orchestrator: http://localhost:8000
- Dashboard:    http://localhost:8501
- API docs:     http://localhost:8000/docs

### 3. Inspect sessions

```bash
# List all sessions
curl http://localhost:8000/sessions | jq

# Get a specific session
curl http://localhost:8000/sessions/<session_id> | jq
```

## Testing with the webhook simulator

Instead of setting up real GitHub webhooks, use the included script to fetch a real issue and POST a synthetic payload:

```bash
# Install deps locally (or run inside the container)
pip install httpx python-dotenv

# Simulate issue #1 being opened
python scripts/simulate_webhook.py --issue 1

# Simulate issue #3 against a different host
python scripts/simulate_webhook.py --issue 3 --url http://localhost:8000
```

The script:
1. Fetches the real issue from `vrnwal/superset` via GitHub API
2. Checks that it has the `auto-remediate` label
3. POSTs a `issues.opened` webhook payload to the orchestrator
4. Prints the orchestrator's response

### Example output

```
Fetching issue #1 from vrnwal/superset...
  Title:  Fix broken import in superset/charts/api.py
  Labels: ['auto-remediate']

POSTing to http://localhost:8000/webhooks/github...
Response: 202
{
  "status": "accepted",
  "event": "issues"
}
```

Then watch the dashboard at http://localhost:8501 for the session to appear and update.

## How it works

1. **Webhook** — `POST /webhooks/github` receives GitHub `issues.opened` events. If the issue has the `auto-remediate` label, a background task calls the Devin API to create a session.

2. **Session creation** — The orchestrator templates a prompt from the issue title/body and POSTs to `https://api.devin.ai/v1/sessions`. The session is persisted to SQLite immediately.

3. **Polling** — APScheduler runs every 60 seconds, fetching updated status for all `running` sessions from the Devin API. Terminal statuses (`blocked`, `finished`, `stopped`) mark the session complete.

4. **Comment** — When a session reaches a terminal state, the orchestrator posts a comment on the original GitHub issue with links to the Devin session and the PR (if one was opened).

5. **Dashboard** — The Streamlit app reads the same SQLite file and shows live metrics: active/completed counts, success rate, median time-to-PR, and a sortable session table.
