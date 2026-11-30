"""History: list of your scans + open any saved report."""
import json
from flask import Blueprint, render_template, request, abort, redirect, url_for, flash
from . import services, stats
from .db import get_db, audit
from .security import login_required, current_user

bp = Blueprint("history", __name__, url_prefix="/history")


@bp.route("")
@login_required
def index():
    q, sv, res = request.args.get("q", "").strip(), request.args.get("svc", ""), request.args.get("res", "")
    sql, args = "SELECT id,service,filename,created_at,checks,ms,flagged_json,thumb FROM scans WHERE user_id=?", [current_user()["id"]]
    if q:
        sql += " AND filename LIKE ?"; args.append("%" + q + "%")
    if sv in services.BY_ID:
        sql += " AND service=?"; args.append(sv)
    if res == "flagged":
        sql += " AND flagged_json!='[]'"
    elif res == "clear":
        sql += " AND flagged_json='[]'"
    rows = [dict(r, flags=json.loads(r["flagged_json"]), ago=stats.ago(r["created_at"]),
                 svc=services.BY_ID.get(r["service"])) for r in get_db().execute(sql + " ORDER BY id DESC LIMIT 300", args)]
    return render_template("history.html", rows=rows, services=services.ORDER, q=q, sv=sv, res=res, page="history")


@bp.route("/<int:sid>")
@login_required
def view(sid):
    r = get_db().execute("SELECT * FROM scans WHERE id=? AND user_id=?", (sid, current_user()["id"])).fetchone()
    if not r:
        abort(404)
    return render_template("history_view.html", r=r, rep=json.loads(r["report_json"] or "{}"), when=stats.ago(r["created_at"]), page="history",
                           svc=services.BY_ID.get(r["service"]))


@bp.post("/<int:sid>/delete")
@login_required
def delete(sid):
    db = get_db()
    db.execute("DELETE FROM scans WHERE id=? AND user_id=?", (sid, current_user()["id"]))
    db.commit()
    flash("Report deleted.")
    return redirect(url_for("history.index"))
