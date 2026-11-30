"""Admin panel: overview, users, all scans, activity log, system/API status."""
import json, secrets, time
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from werkzeug.security import generate_password_hash
from . import services, stats, passwords, sightengine_client as se
from .config import Config
from .db import get_db, audit
from .security import admin_required, current_user
from .auth import USER_RE

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _admins(db):
    return db.execute("SELECT COUNT(*) c FROM users WHERE role='admin' AND active=1").fetchone()["c"]


@bp.route("")
@admin_required
def overview():
    db = get_db()
    users = db.execute("SELECT COUNT(*) c, SUM(active) a FROM users").fetchone()
    top = db.execute("SELECT u.username, COUNT(s.id) n FROM users u LEFT JOIN scans s ON s.user_id=u.id GROUP BY u.id ORDER BY n DESC LIMIT 5").fetchall()
    log = [dict(r, ago=stats.ago(r["created_at"])) for r in db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 12")]
    return render_template("admin/overview.html", s=stats.summary(None), users=users, top=top, log=log, page="admin", tab="overview")


@bp.route("/users", methods=["GET", "POST"])
@admin_required
def users():
    db = get_db()
    if request.method == "POST":
        u, p, role = request.form.get("username", "").strip(), request.form.get("password", ""), request.form.get("role", "user")
        if not USER_RE.match(u):
            flash("Username: 3-30 letters, numbers or . _ -")
        elif passwords.message(p, u):
            flash(passwords.message(p, u))
        else:
            try:
                db.execute("INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                           (u, generate_password_hash(p), "admin" if role == "admin" else "user", time.time()))
                db.commit(); audit("admin_add_user", u); flash("User %s created." % u)
            except Exception:
                flash("That username already exists.")
        return redirect(url_for("admin.users"))
    rows = db.execute("SELECT u.*, (SELECT COUNT(*) FROM scans s WHERE s.user_id=u.id) n FROM users u ORDER BY u.id").fetchall()
    return render_template("admin/users.html", rows=rows, ago=stats.ago, page="admin", tab="users")


@bp.post("/users/<int:uid>/<action>")
@admin_required
def user_action(uid, action):
    db, me = get_db(), current_user()
    t = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not t:
        abort(404)
    last_admin = t["role"] == "admin" and _admins(db) <= 1
    if action == "toggle":
        if t["id"] == me["id"] or (last_admin and t["active"]):
            flash("You cannot disable yourself or the last admin.")
        else:
            db.execute("UPDATE users SET active=? WHERE id=?", (0 if t["active"] else 1, uid)); flash("Status changed for %s." % t["username"])
    elif action == "role":
        if t["id"] == me["id"] or last_admin:
            flash("You cannot change your own role or the last admin.")
        else:
            db.execute("UPDATE users SET role=? WHERE id=?", ("user" if t["role"] == "admin" else "admin", uid)); flash("Role changed for %s." % t["username"])
    elif action == "reset":
        tmp = secrets.token_urlsafe(8)
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(tmp), uid))
        flash("New temporary password for %s: %s  (give it to the user and ask them to change it)" % (t["username"], tmp))
    elif action == "delete":
        if t["id"] == me["id"] or last_admin:
            flash("You cannot delete yourself or the last admin.")
        else:
            db.execute("DELETE FROM users WHERE id=?", (uid,)); flash("User %s and their scans were deleted." % t["username"])
    db.commit()
    audit("admin_" + action, t["username"])
    return redirect(url_for("admin.users"))


@bp.route("/scans")
@admin_required
def scans():
    q, sv = request.args.get("q", "").strip(), request.args.get("svc", "")
    sql, args = "SELECT s.id,s.service,s.filename,s.created_at,s.flagged_json,s.thumb,u.username FROM scans s JOIN users u ON u.id=s.user_id WHERE 1=1", []
    if q:
        sql += " AND (s.filename LIKE ? OR u.username LIKE ?)"; args += ["%" + q + "%"] * 2
    if sv in services.BY_ID:
        sql += " AND s.service=?"; args.append(sv)
    rows = [dict(r, flags=json.loads(r["flagged_json"]), ago=stats.ago(r["created_at"]), svc=services.BY_ID.get(r["service"]))
            for r in get_db().execute(sql + " ORDER BY s.id DESC LIMIT 300", args)]
    return render_template("admin/scans.html", rows=rows, services=services.ORDER, q=q, sv=sv, page="admin", tab="scans")


@bp.route("/scans/<int:sid>")
@admin_required
def scan_view(sid):
    r = get_db().execute("SELECT s.*, u.username FROM scans s JOIN users u ON u.id=s.user_id WHERE s.id=?", (sid,)).fetchone()
    if not r:
        abort(404)
    return render_template("admin/scan_view.html", r=r, rep=json.loads(r["report_json"] or "{}"), when=stats.ago(r["created_at"]), page="admin", tab="scans")


@bp.route("/log")
@admin_required
def log():
    rows = [dict(r, ago=stats.ago(r["created_at"])) for r in get_db().execute("SELECT * FROM audit ORDER BY id DESC LIMIT 300")]
    return render_template("admin/log.html", rows=rows, page="admin", tab="log")


@bp.route("/system", methods=["GET", "POST"])
@admin_required
def system():
    test = None
    if request.method == "POST":
        import base64
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")
        try:
            r = se.check(png, "test.png", ["type"])
            test = ("ok", "Connected ✓ — Sightengine accepted your keys (operations used: %s)." % (r.get("request", {}).get("operations", "?")))
        except se.SightengineError as e:
            test = ("bad", "Failed: %s" % e)
    u = Config.SE_USER
    return render_template("admin/system.html", ready=Config.api_ready(), masked=(u[:3] + "••••" + u[-2:]) if u else "—",
                           db=Config.DB, test=test, page="admin", tab="system")
