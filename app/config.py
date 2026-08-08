"""Configuración de la aplicación por entornos.
Ningún secreto está embebido en el código fuente (OWASP A05:2021).
"""
import os
from datetime import timedelta


class Config:
    """Configuración base común a todos los entornos."""

    SECRET_KEY = os.environ.get("SECRET_KEY")

    # --- Base de datos (SQLAlchemy ORM: previene SQLi por diseño) ---
    ##SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///dermaclinic.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    _basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or "sqlite:///" + os.path.join(_basedir, "instance", "dermaclinic.db")

    # --- Endurecimiento de cookies de sesión ---
    SESSION_COOKIE_HTTPONLY = True      # JavaScript no puede leer la cookie (anti-XSS)
    SESSION_COOKIE_SAMESITE = "Lax"     # Refuerzo anti-CSRF a nivel de navegador
    SESSION_COOKIE_SECURE = False       # Se activa en producción (HTTPS)
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # --- CSRF ---
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600          # El token expira en 1 hora

    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True        # Cookie solo viaja por HTTPS

    def __init__(self):
        if not self.SECRET_KEY:
            raise RuntimeError(
                "SECRET_KEY no definida. La aplicación no puede iniciar en producción."
            )


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
}