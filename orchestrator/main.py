import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from sqlmodel import Session as DBSession, SQLModel, create_engine, select

import devin
from config import AUTO_REMEDIATE_LABEL, DATABASE_URL, GITHUB_REPO
from models import Session, SessionRead
from poller import start_scheduler

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

engine = create_engine(DATABASE_URL, echo=False)


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    scheduler = start_scheduler(engine)
    yield
    scheduler.shutdown()


app = FastAPI(title="Devin Orchestrator", lifespan=lifespan)


async def handle_issue_opened(payload: dict):
    issue = payload.get("issue", {})
    labels = [lbl.get("name", "") for lbl in issue.get("labels", [])]
    if AUTO_REMEDIATE_LABEL not in labels:
        log.info(f"Issue #{issue.get('number')} missing label, skipping")
        return

    issue_number = issue["number"]
    title = issue.get("title", "")
    body = issue.get("body", "") or ""
    repo = payload.get("repository", {}).get("full_name", GITHUB_REPO)

    log.info(f"Creating Devin session for issue #{issue_number}: {title}")
    try:
        data = await devin.create_session(repo, issue_number, title, body)
    except Exception as exc:
        log.error(f"Failed to create Devin session: {exc}")
        return

    session_id = data.get("session_id") or data.get("id")
    if not session_id:
        log.error(f"No session_id in Devin response: {data}")
        return

    session = Session(
        id=session_id,
        issue_number=issue_number,
        issue_title=title,
        issue_body=body,
        repo=repo,
        status="running",
        started_at=datetime.utcnow(),
        session_url=data.get("url"),
        raw_response_json=json.dumps(data),
    )
    with DBSession(engine) as db:
        db.add(session)
        db.commit()
    log.info(f"Session {session_id} created and persisted")


@app.post("/webhooks/github", status_code=202)
async def github_webhook(request: Request, background_tasks: BackgroundTasks):
    event = request.headers.get("X-GitHub-Event", "")
    payload = await request.json()

    if event == "issues" and payload.get("action") == "opened":
        background_tasks.add_task(handle_issue_opened, payload)

    return {"status": "accepted", "event": event}


@app.get("/sessions", response_model=List[SessionRead])
def list_sessions():
    with DBSession(engine) as db:
        sessions = db.exec(select(Session).order_by(Session.started_at.desc())).all()
        return sessions


@app.get("/sessions/{session_id}", response_model=SessionRead)
def get_session(session_id: str):
    with DBSession(engine) as db:
        session = db.get(Session, session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session


@app.get("/health")
def health():
    return {"status": "ok"}
