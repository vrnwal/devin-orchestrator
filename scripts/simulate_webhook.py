#!/usr/bin/env python3
"""
Fetch a real issue from vrnwal/superset and POST a synthetic GitHub
issues.opened webhook payload to the local orchestrator.

Usage:
    python scripts/simulate_webhook.py --issue 1
    python scripts/simulate_webhook.py --issue 3 --url http://localhost:8000
"""
import argparse
import json
import sys

import httpx
from dotenv import load_dotenv
import os

load_dotenv()

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO = os.environ.get("GITHUB_REPO", "vrnwal/superset")


def fetch_issue(issue_number: int) -> dict:
    url = f"https://api.github.com/repos/{REPO}/issues/{issue_number}"
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    resp = httpx.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    return resp.json()


def build_payload(issue: dict) -> dict:
    owner, name = REPO.split("/")
    return {
        "action": "opened",
        "issue": {
            "number": issue["number"],
            "title": issue["title"],
            "body": issue.get("body") or "",
            "html_url": issue["html_url"],
            "labels": issue.get("labels", []),
            "user": issue.get("user", {}),
        },
        "repository": {
            "full_name": REPO,
            "name": name,
            "owner": {"login": owner},
        },
        "sender": {"login": "simulate_webhook"},
    }


def main():
    parser = argparse.ArgumentParser(description="Simulate a GitHub issues.opened webhook")
    parser.add_argument("--issue", type=int, required=True, help="Issue number (1-5)")
    parser.add_argument("--url", default="http://localhost:8000", help="Orchestrator base URL")
    args = parser.parse_args()

    print(f"Fetching issue #{args.issue} from {REPO}...")
    try:
        issue = fetch_issue(args.issue)
    except httpx.HTTPStatusError as e:
        print(f"GitHub API error: {e.response.status_code} {e.response.text}")
        sys.exit(1)

    labels = [lbl["name"] for lbl in issue.get("labels", [])]
    print(f"  Title:  {issue['title']}")
    print(f"  Labels: {labels}")

    payload = build_payload(issue)
    endpoint = f"{args.url}/webhooks/github"

    print(f"\nPOSTing to {endpoint}...")
    resp = httpx.post(
        endpoint,
        json=payload,
        headers={"X-GitHub-Event": "issues", "Content-Type": "application/json"},
        timeout=10,
    )
    print(f"Response: {resp.status_code}")
    print(json.dumps(resp.json(), indent=2))


if __name__ == "__main__":
    main()
