"""Sends e-mail (password reset). Needs SMTP_* values in .env  (Gmail: use an App Password)."""
import smtplib, ssl
from email.message import EmailMessage
from .config import Config


def configured():
    return bool(Config.SMTP_HOST and Config.SMTP_USER and Config.SMTP_PASS)


def send(to, subject, body):
    msg = EmailMessage()
    msg["From"] = Config.MAIL_FROM or Config.SMTP_USER
    msg["To"], msg["Subject"] = to, subject
    msg.set_content(body)
    with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=20) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(Config.SMTP_USER, Config.SMTP_PASS)
        s.send_message(msg)
