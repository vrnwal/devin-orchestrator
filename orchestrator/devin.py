import httpx
from config import DEVIN_API_KEY

BASE_URL = "https://api.devin.ai/v1"
HEADERS = {"Authorization": f"Bearer {DEVIN_API_KEY}"}

TERMINAL_STATUSES = {"blocked", "finished", "stopped"}


def build_prompt(repo: str, issue_number: int, title: str, body: str) -> str:
    return (
        f"You are working on the GitHub repository `{repo}`.\n"
        f"Remediate issue #{issue_number}: '{title}'.\n\n"
        f"Issue details:\n{body}\n\n"
        f"Investigate the codebase, implement a fix, and open a pull request with your changes. "
        f"Reference the issue number in the PR description."
    )


async def create_session(repo: str, issue_number: int, title: str, body: str) -> dict:
    prompt = build_prompt(repo, issue_number, title, body)
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{BASE_URL}/sessions",
            headers=HEADERS,
            json={"prompt": prompt},
        )
        resp.raise_for_status()
        return resp.json()


async def get_session(session_id: str) -> dict:
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(f"{BASE_URL}/sessions/{session_id}", headers=HEADERS)
        resp.raise_for_status()
        return resp.json()


def is_terminal(status: str) -> bool:
    return status in TERMINAL_STATUSES
