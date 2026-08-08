"""Modelo Cita. Entidad CRUD única del sistema."""
from datetime import datetime, timezone, date

from sqlalchemy.orm import validates

from ..extensions import db

# Catálogo cerrado de servicios del Dr. Adonai Badián
TIPOS_CONSULTA = {
    "dermatologia": "Dermatología clínica",
    "estetica": "Medicina estética",
    "venereologia": "Venereología",
}

ESTADOS = {
    "programada": "Programada",
    "reprogramada": "Reprogramada",
    "cancelada": "Cancelada",
    "atendida": "Atendida",
}

HORARIOS_DISPONIBLES = [
    "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
    "12:00", "15:00", "15:30", "16:00", "16:30", "17:00",
    "17:30", "18:00",
]


class Cita(db.Model):
    __tablename__ = "citas"

    id = db.Column(db.Integer, primary_key=True)

    # Aislamiento de datos: toda cita pertenece obligatoriamente a un usuario.
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    tipo_consulta = db.Column(db.String(20), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    hora = db.Column(db.String(5), nullable=False)

    # Dato sensible de salud (Ley N° 29733, art. 2.5).
    motivo = db.Column(db.Text, nullable=True)

    estado = db.Column(db.String(15), nullable=False, default="programada")

    fecha_creacion = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    fecha_actualizacion = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    paciente = db.relationship("Usuario", back_populates="citas")

    __table_args__ = (
        db.Index("ix_citas_agenda", "fecha", "hora"),
    )

    # ------------------------------------------------------------------
    # Validación a nivel de modelo (defensa en profundidad)
    # ------------------------------------------------------------------
    @validates("tipo_consulta")
    def validar_tipo(self, key, valor):
        if valor not in TIPOS_CONSULTA:
            raise ValueError("Tipo de consulta no permitido.")
        return valor

    @validates("estado")
    def validar_estado(self, key, valor):
        if valor not in ESTADOS:
            raise ValueError("Estado de cita no permitido.")
        return valor

    @validates("hora")
    def validar_hora(self, key, valor):
        if valor not in HORARIOS_DISPONIBLES:
            raise ValueError("Horario fuera de la agenda de atención.")
        return valor

    # ------------------------------------------------------------------
    # Reglas de negocio
    # ------------------------------------------------------------------
    @property
    def tipo_legible(self):
        return TIPOS_CONSULTA.get(self.tipo_consulta, "—")

    @property
    def estado_legible(self):
        return ESTADOS.get(self.estado, "—")

    @property
    def es_pasada(self):
        return self.fecha < date.today()

    @property
    def es_editable(self):
        """Solo se modifican citas futuras que no estén cerradas."""
        return self.estado in ("programada", "reprogramada") and not self.es_pasada

    def pertenece_a(self, usuario_id):
        """Verificación explícita de propiedad (control A01:2021)."""
        return self.user_id == usuario_id

    def __repr__(self):
        return f"<Cita id={self.id} user_id={self.user_id} estado={self.estado}>"