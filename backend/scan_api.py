"""POST /api/<service>/analyze – runs a scan, saves the report in the database, returns HTML."""
import base64, io, json, os, time
from flask import Blueprint, request, jsonify, render_template
from PIL import Image, ImageOps
from . import services
from .config import Config
from .db import get_db
from .security import login_required, current_user
from .services.base import run_service

bp = Blueprint("api", __name__, url_prefix="/api")


def _thumb(data):
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        im.thumbnail((360, 360))
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=78)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def _shrink(data):
    """Phone photos are huge; sending a smaller copy makes scans much faster."""
    if len(data) <= 900_000:
        return data
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        im.thumbnail((2048, 2048))
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=90)
        return buf.getvalue() if len(buf.getvalue()) < len(data) else data
    except Exception:
        return data


@bp.post("/<sid>/analyze")
@login_required
def analyze(sid):
    svc = services.get(sid)
    if not svc:
        return jsonify(ok=False, error="Unknown service."), 404
    f = request.files.get("image")
    if not f:
        return jsonify(ok=False, error="Please choose an image."), 400
    data = f.read()
    try:
        Image.open(io.BytesIO(data)).verify()
    except Exception:
        return jsonify(ok=False, error="That file is not a valid image."), 400
    if services.NEEDS_API[sid] and not Config.api_ready():
        return jsonify(ok=False, error="Sightengine API keys are missing. Add them to the .env file and restart."), 503
    name = os.path.basename(f.filename or "image")[:120]
    keys = request.form.getlist("features")
    opts = {"list_id": request.form.get("list_id", ""), "add_to_list": request.form.get("add_to_list")}
    rep = run_service(svc, keys, data if sid == "exif" else _shrink(data), name, opts)
    thumb = _thumb(data)
    stored = rep
    js = json.dumps(stored)
    if len(js) > 200000:  # keep the saved report valid JSON
        stored = dict(rep, raw=None)
        js = json.dumps(stored)
    db = get_db()
    cur = db.execute("INSERT INTO scans(user_id,service,filename,created_at,checks,faces,ms,flagged_json,thumb,report_json) VALUES(?,?,?,?,?,?,?,?,?,?)",
                     (current_user()["id"], sid, name, time.time(), rep["checks"], rep["faces"], rep["ms"],
                      json.dumps(rep["flagged"]), thumb, js))
    db.commit()
    return jsonify(ok=True, scan_id=cur.lastrowid, flagged=len(rep["flagged"]), html=render_template("partials/report.html", rep=rep, thumb=thumb))
