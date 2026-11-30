"""Profile page: your details, your numbers, email, change password."""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash
from . import stats, passwords
from .db import get_db, audit
from .security import login_required, current_user

bp = Blueprint("profile", __name__, url_prefix="/profile")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.route("", methods=["GET", "POST"])
@login_required
def index():
    me, db = current_user(), get_db()
    if request.method == "POST":
        if request.form.get("action") == "email":
            email = request.form.get("email", "").strip()[:120]
            if email and not EMAIL_RE.match(email):
                flash("That email address does not look right.")
            else:
                try:
                    db.execute("UPDATE users SET email=? WHERE id=?", (email or None, me["id"]))
                    db.commit()
                    audit("email_change")
                    flash("Email saved." if email else "Email removed.")
                except Exception:
                    flash("That email is already used by another account.")
        else:
            cur, new, con = request.form.get("current", ""), request.form.get("new", ""), request.form.get("confirm", "")
            if not check_password_hash(me["password_hash"], cur):
                flash("Current password is wrong.")
            elif passwords.message(new, me["username"]):
                flash(passwords.message(new, me["username"]))
            elif new != con:
                flash("New passwords do not match.")
            else:
                db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(new), me["id"]))
                db.commit()
                audit("password_change")
                flash("Password updated.")
        return redirect(url_for("profile.index"))
    return render_template("profile.html", s=stats.summary(me["id"]), page="profile")
