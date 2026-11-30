"""Login, register (with e-mail + strong password), forgot/reset password, logout. First account = admin."""
import hashlib, io, random, re, secrets, time
from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify, Response
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from werkzeug.security import generate_password_hash, check_password_hash
from . import mailer, passwords
from .db import get_db, audit
from .security import current_user

bp = Blueprint("auth", __name__)
USER_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
FAILS = {}


def _blocked(ip, add=False):
    FAILS[ip] = [t for t in FAILS.get(ip, []) if time.time() - t < 60]
    if add:
        FAILS[ip].append(time.time())
    return len(FAILS[ip]) >= 15


CAPTCHA_AFTER = 3          # failed attempts before the captcha is asked
CAPTCHA_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O/1/I to avoid confusion


def _need_captcha(ip):
    """Captcha is required after 3 failed logins (counted per IP for 1 minute and per browser session)."""
    _blocked(ip)
    return len(FAILS.get(ip, [])) >= CAPTCHA_AFTER or session.get("fails", 0) >= CAPTCHA_AFTER


@bp.route("/captcha.png")
def captcha():
    """Draws a fresh 5-character captcha with Pillow and keeps the answer in the session."""
    code = "".join(random.choices(CAPTCHA_CHARS, k=5))
    session["captcha"] = code
    img = Image.new("RGB", (170, 54), (244, 247, 252))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.load_default(size=30)
    except TypeError:                       # very old Pillow
        font = ImageFont.load_default()
    for i, ch in enumerate(code):
        d.text((12 + i * 30, random.randint(6, 14)), ch, fill=(random.randint(10, 80), random.randint(10, 80), random.randint(60, 140)), font=font)
    for _ in range(7):
        d.line([(random.randint(0, 170), random.randint(0, 54)), (random.randint(0, 170), random.randint(0, 54))], fill=(random.randint(90, 170),) * 3, width=1)
    for _ in range(120):
        d.point((random.randint(0, 169), random.randint(0, 53)), fill=(random.randint(60, 180),) * 3)
    img = img.filter(ImageFilter.SMOOTH_MORE)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    resp = Response(buf.getvalue(), mimetype="image/png")
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        nxt = request.args.get("next", "")
        if nxt.startswith("/") and not nxt.startswith("//"):
            session["next"] = nxt
        return redirect(url_for("main.dashboard")) if current_user() else render_template("login.html")
    ip = request.remote_addr or "x"
    if _blocked(ip):
        return jsonify(ok=False, error="Too many attempts. Please wait and try again."), 429
    u, p = request.form.get("username", "").strip(), request.form.get("password", "")
    if _need_captcha(ip):
        typed = request.form.get("captcha", "").strip().upper()
        real = session.pop("captcha", "")          # one-time use
        if not typed:
            return jsonify(ok=False, captcha=True, error="Please enter the captcha code."), 400
        if not real or typed != real:
            _blocked(ip, add=True)
            return jsonify(ok=False, captcha=True, error="Captcha is wrong. Try the new code."), 400
    db = get_db()
    row = db.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
    if row and check_password_hash(row["password_hash"], p):
        if not row["active"]:
            return jsonify(ok=False, error="This account is disabled. Ask the admin."), 403
        nxt = session.get("next")
        FAILS.pop(ip, None)
        session.clear()
        session["uid"] = row["id"]
        db.execute("UPDATE users SET last_login=? WHERE id=?", (time.time(), row["id"]))
        db.commit()
        audit("login", uid=row["id"], username=row["username"])
        return jsonify(ok=True, redirect=nxt if nxt and nxt.startswith("/") and not nxt.startswith("//") else url_for("main.dashboard"))
    _blocked(ip, add=True)
    session["fails"] = session.get("fails", 0) + 1
    audit("login_failed", username=u[:30])
    return jsonify(ok=False, captcha=_need_captcha(ip), error="Invalid username or password."), 401


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")
    u, e = request.form.get("username", "").strip(), request.form.get("email", "").strip().lower()[:120]
    p, c = request.form.get("password", ""), request.form.get("confirm", "")
    if not USER_RE.match(u):
        return jsonify(ok=False, error="Username must be 3-30 characters (letters, numbers, . _ -)."), 400
    if not EMAIL_RE.match(e):
        return jsonify(ok=False, error="Please enter a valid email address (for example your Gmail)."), 400
    if passwords.message(p, u):
        return jsonify(ok=False, error=passwords.message(p, u)), 400
    if p != c:
        return jsonify(ok=False, error="Passwords do not match."), 400
    db = get_db()
    first = db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"] == 0
    if db.execute("SELECT 1 FROM users WHERE lower(email)=?", (e,)).fetchone():
        return jsonify(ok=False, error="This email is already registered. Try signing in or use Forgot password."), 409
    try:
        cur = db.execute("INSERT INTO users(username,password_hash,role,created_at,email) VALUES(?,?,?,?,?)",
                         (u, generate_password_hash(p), "admin" if first else "user", time.time(), e))
        db.commit()
    except Exception:
        return jsonify(ok=False, error="Username already taken."), 409
    audit("register", "first user → admin" if first else "", uid=cur.lastrowid, username=u)
    return jsonify(ok=True, redirect=url_for("auth.login"))


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    link = sent = err = None
    if request.method == "POST":
        if _blocked(request.remote_addr or "x", add=True):
            err = "Too many attempts. Please wait a few minutes."
        else:
            u, e = request.form.get("username", "").strip(), request.form.get("email", "").strip().lower()
            db = get_db()
            row = db.execute("SELECT * FROM users WHERE username=? AND lower(email)=? AND active=1", (u, e)).fetchone()
            sent = True                                        # same answer whether or not it matched
            if row:
                tok = secrets.token_urlsafe(32)
                db.execute("INSERT INTO resets(user_id,token_hash,expires) VALUES(?,?,?)", (row["id"], hashlib.sha256(tok.encode()).hexdigest(), time.time() + 1800))
                db.commit()
                url = url_for("auth.reset", token=tok, _external=True)
                audit("forgot_password", uid=row["id"], username=row["username"])
                if mailer.configured():
                    try:
                        mailer.send(e, "FOREN-SCAN password reset", "Hello %s,\n\nOpen this link within 30 minutes to choose a new password:\n%s\n\nIf you did not ask for this, ignore this email." % (row["username"], url))
                    except Exception:
                        sent, err = None, "Could not send the email. Check the SMTP settings in .env."
                else:
                    link = url                                  # local mode: no mail server configured
    return render_template("forgot.html", link=link, sent=sent, err=err, mail=mailer.configured())


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    db = get_db()
    row = db.execute("SELECT r.id rid, r.user_id, u.username FROM resets r JOIN users u ON u.id=r.user_id WHERE r.token_hash=? AND r.expires>?",
                     (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
    if not row:
        return render_template("reset.html", bad=True)
    if request.method == "POST":
        p, c = request.form.get("password", ""), request.form.get("confirm", "")
        msg = passwords.message(p, row["username"]) or ("Passwords do not match." if p != c else None)
        if msg:
            return render_template("reset.html", username=row["username"], err=msg)
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(p), row["user_id"]))
        db.execute("DELETE FROM resets WHERE user_id=?", (row["user_id"],))
        db.commit()
        audit("password_reset", uid=row["user_id"], username=row["username"])
        return render_template("reset.html", done=True)
    return render_template("reset.html", username=row["username"])


@bp.route("/logout")
def logout():
    if session.get("uid"):
        audit("logout")
    session.clear()
    return redirect(url_for("main.dashboard"))
