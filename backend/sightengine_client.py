"""Thin client for the Sightengine image API (https://sightengine.com/docs)."""
import requests
from .config import Config

URL = "https://api.sightengine.com/1.0/check.json"


class SightengineError(Exception):
    def __init__(self, msg, code=None):
        super().__init__(msg)
        self.code = code


def check(data, filename, models=None, extra=None, timeout=60):
    if not Config.api_ready():
        raise SightengineError("API keys are missing. Add SIGHTENGINE_API_USER and SIGHTENGINE_API_SECRET to the .env file.")
    form = {"api_user": Config.SE_USER, "api_secret": Config.SE_SECRET}
    if models:
        form["models"] = ",".join(models)
    if extra:
        form.update(extra)
    try:
        r = requests.post(URL, data=form, files={"media": (filename or "image", data)}, timeout=timeout)
    except requests.RequestException as e:
        raise SightengineError("Could not reach Sightengine (%s). Check your internet connection." % e.__class__.__name__)
    try:
        j = r.json()
    except ValueError:
        raise SightengineError("Sightengine sent an unreadable answer (HTTP %s)." % r.status_code)
    if j.get("status") != "success":
        err = j.get("error") or {}
        raise SightengineError(err.get("message") or "Unknown API error", err.get("code"))
    return j


def friendly(e):
    msg = str(e)
    low = msg.lower()
    if "key" in low and ("missing" in low or "invalid" in low or "secret" in low):
        return msg + " Check the keys in your .env file."
    return msg + " (Your Sightengine plan may not include this model, or the model name has changed.)"
