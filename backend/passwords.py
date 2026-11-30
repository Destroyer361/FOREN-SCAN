"""One password policy for sign-up, reset, profile and admin. (The browser popup in static/js/pwpolicy.js mirrors it.)"""
import re

COMMON = {"password", "password1", "password123", "passw0rd", "p@ssw0rd", "12345678", "123456789", "1234567890", "qwerty123", "qwertyuiop",
          "iloveyou", "admin123", "welcome1", "welcome123", "letmein123", "abc12345", "11111111", "changeme", "test1234", "india123", "football1"}
RULES = [
    ("At least 8 characters", lambda p, u: len(p) >= 8),
    ("An uppercase letter (A-Z)", lambda p, u: re.search(r"[A-Z]", p)),
    ("A lowercase letter (a-z)", lambda p, u: re.search(r"[a-z]", p)),
    ("A number (0-9)", lambda p, u: re.search(r"\d", p)),
    ("A special character (! @ # $ % ...)", lambda p, u: re.search(r"[^A-Za-z0-9]", p)),
    ("Not a common password and not your username", lambda p, u: p.lower() not in COMMON and not (u and len(u) >= 3 and u.lower() in p.lower())),
]


def problems(password, username=""):
    return [label for label, ok in RULES if not ok(password or "", username or "")]


def message(password, username=""):
    p = problems(password, username)
    return ("Weak password. It needs: " + "; ".join(p) + ".") if p else None
