import json
import logging
from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session as DBSession, select

import devin
import github
from config import POLL_INTERVAL_SECONDS
from models import Session

log = logging.getLogger(__name__)


async def poll_sessions(engine):
    from sqlmodel import Session as DBSession, select

    with DBSession(engine) as db:
        active = db.exec(
            select(Session).where(Session.status == "running")
        ).all()

    if not active:
        return

    log.info(f"Polling {len(active)} active session(s)")
    for session in active:
        try:
            data = await devin.get_session(session.id)
            status = data.get("status", "running")
            pr_url = data.get("pull_request", {}).get("url") if data.get("pull_request") else None

            with DBSession(engine) as db:
                s = db.get(Session, session.id)
                if s is None:
                    continue
                s.status = status
                s.raw_response_json = json.dumps(data)
                if pr_url:
                    s.pr_url = pr_url
                if devin.is_terminal(status):
                    s.completed_at = datetime.utcnow()
                db.add(s)
                db.commit()
                db.refresh(s)

            if devin.is_terminal(status):
                log.info(f"Session {session.id} is terminal ({status}), posting comment")
                comment = github.build_completion_comment(session.id, pr_url)
                await github.post_issue_comment(session.issue_number, comment)

        except Exception as exc:
            log.error(f"Error polling session {session.id}: {exc}")


def start_scheduler(engine) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        poll_sessions,
        "interval",
        seconds=POLL_INTERVAL_SECONDS,
        args=[engine],
        id="poll_sessions",
        replace_existing=True,
    )
    scheduler.start()
    log.info(f"Poller started (every {POLL_INTERVAL_SECONDS}s)")
    return scheduler
