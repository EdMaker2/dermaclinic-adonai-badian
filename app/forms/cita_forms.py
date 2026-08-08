"""Formularios del CRUD de citas."""
from datetime import date, timedelta

from flask_wtf import FlaskForm
from wtforms import SelectField, TextAreaField, SubmitField, HiddenField
from wtforms.validators import DataRequired, Length, ValidationError

from ..models.cita import TIPOS_CONSULTA, HORARIOS_DISPONIBLES

MAX_DIAS_ANTICIPACION = 60


class CitaForm(FlaskForm):
    tipo_consulta = SelectField(
        "Tipo de consulta",
        choices=[(k, v) for k, v in TIPOS_CONSULTA.items()],
        validators=[DataRequired()],
    )
    fecha = HiddenField("Fecha", validators=[DataRequired(message="Seleccione una fecha.")])
    hora = SelectField(
        "Hora",
        choices=[(h, h) for h in HORARIOS_DISPONIBLES],
        validators=[DataRequired()],
    )
    motivo = TextAreaField(
        "Motivo de consulta (información confidencial)",
        validators=[Length(max=500, message="Máximo 500 caracteres.")],
    )
    submit = SubmitField("Confirmar cita")

    def validate_fecha(self, field):
        """No se permiten citas en el pasado ni fuera de la ventana de agenda."""
        try:
            fecha_obj = date.fromisoformat(field.data)
        except (ValueError, TypeError):
            raise ValidationError("Formato de fecha inválido.")

        hoy = date.today()
        if fecha_obj < hoy:
            raise ValidationError("No se pueden agendar citas en fechas pasadas.")
        if fecha_obj > hoy + timedelta(days=MAX_DIAS_ANTICIPACION):
            raise ValidationError(
                f"Solo se agenda con un máximo de {MAX_DIAS_ANTICIPACION} días de anticipación."
            )
        if fecha_obj.weekday() == 6:  # domingo
            raise ValidationError("El consultorio no atiende los domingos.")

        field.data = fecha_obj  # se reemplaza el string por un date real


class CancelarCitaForm(FlaskForm):
    """Formulario mínimo, solo para portar el token CSRF en el POST de cancelación.

    Cancelar una cita NUNCA debe hacerse con un enlace GET: un GET es
    trivialmente falsificable (basta un <img src="/citas/5/cancelar">
    en una página externa). Por eso incluso 'solo cancelar' es un form POST.
    """
    submit = SubmitField("Cancelar cita")