"""Application Factory de Dermaclinic Adonai Badián."""
import os
import logging
from flask import Flask, render_template
from dotenv import load_dotenv

from .config import config_by_name
from .extensions import db, login_manager, csrf
from .cli import registrar_comandos

load_dotenv()


def create_app(config_name=None):
    config_name = config_name or os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name]())

    os.makedirs(app.instance_path, exist_ok=True)

    _configure_logging(app)
    _register_extensions(app)
    _register_blueprints(app)
    _register_error_handlers(app)
    _register_security_headers(app)

    registrar_comandos(app)

    with app.app_context():
        from . import models  # noqa: F401
        db.create_all()

    app.logger.info("Aplicación iniciada en modo '%s'", config_name)
    return app


def _configure_logging(app):
    """Log de eventos de seguridad hacia consola (requisito de la consigna)."""
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("[%(asctime)s] %(levelname)s in %(module)s: %(message)s")
    )
    app.logger.handlers.clear()
    app.logger.addHandler(handler)
    app.logger.setLevel(getattr(logging, app.config["LOG_LEVEL"], logging.INFO))


def _register_extensions(app):
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)


#def _register_blueprints(app):
    #from .routes.main import main_bp
    #app.register_blueprint(main_bp)
    ## Fase 4: auth_bp y citas_bp
def _register_blueprints(app):
    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.citas import citas_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(citas_bp)


def _register_error_handlers(app):
    """Páginas de error propias: nunca exponen trazas técnicas (A05:2021)."""

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(error):
        app.logger.warning("Acceso prohibido: %s", error)
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        app.logger.error("Error interno: %s", error, exc_info=True)
        return render_template("errors/500.html"), 500


def _register_security_headers(app):
    """Cabeceras HTTP de seguridad aplicadas a toda respuesta."""

    @app.after_request
    def set_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "script-src 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'; "
            "base-uri 'self'"
        )
        return response