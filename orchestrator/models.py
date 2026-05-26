from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
import json


class Session(SQLModel, table=True):
    id: str = Field(primary_key=True)  # Devin session_id
    issue_number: int
    issue_title: str
    issue_body: str
    repo: str
    status: str = "running"
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    pr_url: Optional[str] = None
    session_url: Optional[str] = None  # URL returned by Devin API (not constructed)
    raw_response_json: Optional[str] = None  # JSON string


class SessionRead(SQLModel):
    id: str
    issue_number: int
    issue_title: str
    issue_body: str
    repo: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime]
    pr_url: Optional[str]
    session_url: Optional[str]
    raw_response_json: Optional[str]
