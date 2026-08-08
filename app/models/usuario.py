"""Modelo Usuario (paciente). Único rol del sistema."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from ..extensions import db, login_manager


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre_completo = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    telefono = db.Column(db.String(20), nullable=True)

    # Nunca se almacena la contraseña en claro. Solo su derivación criptográfica.
    password_hash = db.Column(db.String(255), nullable=False)

    fecha_registro = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    activo = db.Column(db.Boolean, nullable=False, default=True)

    citas = db.relationship(
        "Cita",
        back_populates="paciente",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    # ------------------------------------------------------------------
    # Gestión de credenciales
    # ------------------------------------------------------------------
    @property
    def password(self):
        """Bloquea la lectura de la contraseña por diseño."""
        raise AttributeError("La contraseña no es un atributo legible.")

    @password.setter
    def password(self, texto_plano):
        self.set_password(texto_plano)

    def set_password(self, texto_plano):
        """Deriva la contraseña con scrypt (KDF con coste de memoria).

        scrypt es resistente a ataques con GPU/ASIC. Werkzeug genera un salt
        aleatorio único por usuario, lo que anula el uso de rainbow tables.
        """
        self.password_hash = generate_password_hash(
            texto_plano, method="scrypt", salt_length=16
        )

    def check_password(self, texto_plano):
        """Comparación en tiempo constante (mitiga timing attacks)."""
        return check_password_hash(self.password_hash, texto_plano)

    # ------------------------------------------------------------------
    def is_active(self):
        return self.activo

    def __repr__(self):
        # Nunca exponer email ni hash en logs o trazas.
        return f"<Usuario id={self.id}>"


@login_manager.user_loader
def cargar_usuario(user_id):
    """Flask-Login recarga el usuario desde el ID guardado en la sesión."""
    try:
        return db.session.get(Usuario, int(user_id))
    except (TypeError, ValueError):
        return None