"""Who is logged in + route guards."""
from functools import wraps
from flask import g, session, redirect, url_for, request, jsonify, abort
from .db import get_db


def current_user():
    if "me" not in g:
        row = None
        if session.get("uid"):
            row = get_db().execute("SELECT * FROM users WHERE id=? AND active=1", (session["uid"],)).fetchone()
        g.me = row
    return g.me


def login_required(fn):
    @wraps(fn)
    def wrap(*a, **k):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify(ok=False, error="Please sign in again."), 401
            session["next"] = request.full_path.rstrip("?")   # come back here after login
            return redirect(url_for("auth.login"))
        return fn(*a, **k)
    return wrap


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrap(*a, **k):
        if current_user()["role"] != "admin":
            abort(403)
        return fn(*a, **k)
    return wrap
