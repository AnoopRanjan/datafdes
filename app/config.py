"""Application configuration and runtime settings."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "academy.db"
DATABASE_URL = os.getenv("ACADEMY_DATABASE_URL", f"sqlite:///{DB_PATH}")

APP_TITLE = "Data + AI + FDE Learning Academy"
APP_SUBTITLE = "35-Day Career Transformation"
HOST = os.getenv("ACADEMY_HOST", "127.0.0.1")
PORT = int(os.getenv("ACADEMY_PORT", "8000"))

LEARNER_PROFILE = {
    "experience_years": 13.5,
    "background": ".NET, Microsoft Azure, Cloud Architecture, Application Modernization, Technical Leadership",
    "target_roles": [
        "Forward Deployed Engineer",
        "AI Solution Architect",
        "Azure Data Architect",
        "Data Engineering Advisor",
        "Enterprise AI Technical Consultant",
        "Data and AI Technical Advisor",
    ],
    "default_daily_hours": 3.0,
    "total_days": 35,
}
