"""All settings live here. Secrets come from the .env file (never hard-code them)."""
import os
from dotenv import load_dotenv

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE, ".env"))


class Config:
    BASE = BASE
    SE_USER = os.getenv("SIGHTENGINE_API_USER", "").strip()
    SE_SECRET = os.getenv("SIGHTENGINE_API_SECRET", "").strip()
    MAX_MB = int(os.getenv("MAX_UPLOAD_MB", "12"))
    DB = os.path.join(BASE, "instance", "foren_scan.db")

    SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "").strip()
    SMTP_PASS = os.getenv("SMTP_PASS", "").strip()
    MAIL_FROM = os.getenv("MAIL_FROM", "").strip()

    @classmethod
    def api_ready(cls):
        return bool(cls.SE_USER and cls.SE_SECRET)
