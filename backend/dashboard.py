"""Home dashboard (open to everyone) and the scanner page of each service (login needed)."""
from flask import Blueprint, render_template, abort
from . import services, stats
from .security import login_required, current_user

bp = Blueprint("main", __name__)


@bp.route("/dashboard")
def dashboard():
    me = current_user()
    return render_template("dashboard.html", s=stats.summary(me["id"] if me else -1), services=services.ORDER, page="services")


@bp.route("/service/<sid>")
@login_required
def service(sid):
    svc = services.get(sid)
    if not svc:
        abort(404)
    return render_template("service.html", svc=svc, page="services", api_ready=True)
