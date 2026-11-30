"""App factory. Each area of the product is its own blueprint/file."""
import os, time
from flask import Flask, jsonify, request, render_template
from .config import Config
from .db import init_db, close_db
from .security import current_user
from . import services, stats


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    key_file = os.path.join(Config.BASE, "instance", "secret.key")
    os.makedirs(os.path.dirname(key_file), exist_ok=True)
    if not os.path.exists(key_file):
        import secrets
        open(key_file, "w").write(secrets.token_hex(32))
    app.secret_key = open(key_file).read().strip()
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=Config.MAX_MB * 1024 * 1024)
    init_db()
    app.teardown_appcontext(close_db)

    from . import auth, dashboard, scan_api, history, profile, admin, exports
    for m in (auth, dashboard, scan_api, history, profile, admin, exports):
        app.register_blueprint(m.bp)

    @app.context_processor
    def inject():
        return dict(me=current_user(), ago=stats.ago, all_services=services.ORDER)

    @app.template_filter("pct")
    def pct(p): return int(round(float(p) * 100))

    @app.template_filter("level")
    def level(p): p = float(p); return "Very low" if p < .2 else "Low" if p < .5 else "Medium" if p < .8 else "High"

    @app.template_filter("dt")
    def dt(t): return time.strftime("%d %b %Y, %H:%M", time.localtime(t)) if t else "—"

    @app.errorhandler(413)
    def too_big(_):
        return jsonify(ok=False, error="Image is too large (max %d MB)." % Config.MAX_MB), 413

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("error.html", code=403, msg="You do not have access to this page."), 403

    @app.errorhandler(404)
    def missing(_):
        if request.path.startswith("/api/"):
            return jsonify(ok=False, error="Not found."), 404
        return render_template("error.html", code=404, msg="Page not found."), 404

    return app
