"""Instancias de extensiones sin vincular a una app concreta.
Permite el patrón Application Factory y evita importaciones circulares.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.login"
login_manager.login_message = "Debe iniciar sesión para acceder a esta sección."
login_manager.login_message_category = "warning"
login_manager.session_protection = "strong"  # Invalida sesión si cambia la huella del cliente