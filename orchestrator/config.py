import os
from dotenv import load_dotenv

load_dotenv()

DEVIN_API_KEY = os.environ["DEVIN_API_KEY"]
DEVIN_ORG_ID = os.environ.get("DEVIN_ORG_ID", "")
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
GITHUB_REPO = os.environ["GITHUB_REPO"]  # e.g. vrnwal/superset
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:////data/orchestrator.db")
POLL_INTERVAL_SECONDS = int(os.environ.get("POLL_INTERVAL_SECONDS", "60"))
AUTO_REMEDIATE_LABEL = os.environ.get("AUTO_REMEDIATE_LABEL", "auto-remediate")
