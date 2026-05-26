import httpx
from config import GITHUB_TOKEN, GITHUB_REPO

BASE_URL = "https://api.github.com"
HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
}


async def post_issue_comment(issue_number: int, body: str) -> dict:
    url = f"{BASE_URL}/repos/{GITHUB_REPO}/issues/{issue_number}/comments"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(url, headers=HEADERS, json={"body": body})
        resp.raise_for_status()
        return resp.json()


def build_completion_comment(session_url: str | None, pr_url: str | None) -> str:
    session_ref = session_url or "(session URL unavailable)"
    if pr_url:
        return (
            f"Devin completed remediation.\n"
            f"Session: {session_ref}\n"
            f"PR: {pr_url}"
        )
    return (
        f"Devin session completed (no PR opened).\n"
        f"Session: {session_ref}"
    )
