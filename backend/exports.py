"""Export PDF: make a PDF of any saved report, and list everything you exported."""
import json, re, time
from flask import Blueprint, render_template, redirect, url_for, abort, Response, flash
from . import services, stats, pdf_report
from .db import get_db, audit
from .security import login_required, current_user

bp = Blueprint("exports", __name__, url_prefix="/exports")


@bp.route("")
@login_required
def index():
    rows = [dict(r, ago=stats.ago(r["created_at"]), svc=services.BY_ID.get(r["service"]))
            for r in get_db().execute("SELECT id,scan_id,name,service,created_at,size FROM exports WHERE user_id=? ORDER BY id DESC", (current_user()["id"],))]
    return render_template("exports.html", rows=rows, page="exports")


@bp.route("/new/<int:sid>")
@login_required
def new(sid):
    me, db = current_user(), get_db()
    s = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
    if not s or (s["user_id"] != me["id"] and me["role"] != "admin"):
        abort(404)
    ex = db.execute("SELECT id FROM exports WHERE user_id=? AND scan_id=?", (me["id"], sid)).fetchone()
    if not ex:
        rep = json.loads(s["report_json"] or "{}")
        owner = db.execute("SELECT username FROM users WHERE id=?", (s["user_id"],)).fetchone()["username"]
        pdf = pdf_report.build(rep, dict(filename=s["filename"], user=owner, id=sid, when=time.strftime("%d %b %Y, %H:%M", time.localtime(s["created_at"]))), s["thumb"])
        name = "FOREN-SCAN_%s_%s_%s.pdf" % (s["service"], re.sub(r"[^A-Za-z0-9_-]", "_", (s["filename"] or "image").rsplit(".", 1)[0])[:40], time.strftime("%Y%m%d-%H%M"))
        cur = db.execute("INSERT INTO exports(user_id,scan_id,name,service,created_at,size,pdf) VALUES(?,?,?,?,?,?,?)", (me["id"], sid, name, s["service"], time.time(), len(pdf), pdf))
        db.commit()
        audit("export_pdf", name)
        ex = {"id": cur.lastrowid}
    return redirect(url_for("exports.download", eid=ex["id"]))


@bp.route("/<int:eid>/download")
@login_required
def download(eid):
    me = current_user()
    r = get_db().execute("SELECT * FROM exports WHERE id=?", (eid,)).fetchone()
    if not r or (r["user_id"] != me["id"] and me["role"] != "admin"):
        abort(404)
    return Response(r["pdf"], mimetype="application/pdf", headers={"Content-Disposition": 'attachment; filename="%s"' % r["name"]})


@bp.post("/<int:eid>/delete")
@login_required
def delete(eid):
    db = get_db()
    db.execute("DELETE FROM exports WHERE id=? AND user_id=?", (eid, current_user()["id"]))
    db.commit()
    flash("Export deleted.")
    return redirect(url_for("exports.index"))
