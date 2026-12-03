"""
app.py - Flask application factory + entry point.
"""
import logging
import os
from logging.handlers import RotatingFileHandler

from flask import Flask, jsonify, render_template
from sqlalchemy import text

from config import get_config
from extensions import db, login_manager, csrf, migrate


def create_app(config_object=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object or get_config())
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    _configure_logging(app)

    # Import models so SQLAlchemy knows them
    with app.app_context():
        import models  # noqa: F401

    _register_blueprints(app)
    _register_error_handlers(app)

    @app.route("/health")
    def health():
        status = {"app": "ok", "database": "unknown", "db_name": None}
        try:
            result = db.session.execute(text("SELECT DATABASE();"))
            status["database"] = "connected"
            status["db_name"] = result.scalar()
            return jsonify(status), 200
        except Exception as exc:
            app.logger.exception("DB health check failed")
            status["database"] = "error"
            status["error"] = str(exc)
            return jsonify(status), 500

    return app


def _register_blueprints(app: Flask):
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.users import users_bp
    from routes.branches import branches_bp
    from routes.materials import materials_bp
    from routes.assets import assets_bp
    from routes.inventory import inventory_bp
    from routes.dispatch import dispatch_bp
    from routes.repairs import repairs_bp
    from routes.returns import returns_bp
    from routes.movements import movements_bp
    from routes.reports import reports_bp
    from routes.notifications import notifications_bp
    from routes.search import search_bp
    from routes.admin_tools import admin_tools_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(branches_bp)
    app.register_blueprint(materials_bp)
    app.register_blueprint(assets_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(dispatch_bp)
    app.register_blueprint(repairs_bp)
    app.register_blueprint(returns_bp)
    app.register_blueprint(movements_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(search_bp)
    app.register_blueprint(admin_tools_bp)


def _register_error_handlers(app: Flask):
    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        app.logger.exception("500 error")
        return render_template("errors/500.html"), 500


def _configure_logging(app: Flask):
    log_dir = os.path.join(app.instance_path, "logs")
    os.makedirs(log_dir, exist_ok=True)
    handler = RotatingFileHandler(
        os.path.join(log_dir, "app.log"),
        maxBytes=2_000_000,
        backupCount=5,
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    handler.setLevel(logging.INFO)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config["DEBUG"])