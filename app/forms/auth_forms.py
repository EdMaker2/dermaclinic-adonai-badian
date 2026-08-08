"""Formularios de registro y autenticación."""
import re

from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField
from wtforms.validators import (
    DataRequired, Email, Length, EqualTo, ValidationError, Optional, Regexp
)

from ..models import Usuario


def validar_password_fuerte(form, field):
    """Política de contraseñas (OWASP ASVS 2.1).

    Se hace como validador de función, no solo con Regexp, para poder
    devolver un mensaje distinto según qué regla falla exactamente.
    """
    valor = field.data
    errores = []

    if len(valor) < 10:
        errores.append("al menos 10 caracteres")
    if not re.search(r"[A-Z]", valor):
        errores.append("una letra mayúscula")
    if not re.search(r"[a-z]", valor):
        errores.append("una letra minúscula")
    if not re.search(r"[0-9]", valor):
        errores.append("un número")
    if not re.search(r"[^A-Za-z0-9]", valor):
        errores.append("un símbolo especial")

    if errores:
        raise ValidationError("La contraseña debe tener " + ", ".join(errores) + ".")


class RegistroForm(FlaskForm):
    nombre_completo = StringField(
        "Nombre completo",
        validators=[DataRequired(message="El nombre es obligatorio."), Length(min=3, max=120)],
    )
    email = StringField(
        "Correo electrónico",
        validators=[DataRequired(), Email(message="Ingrese un correo válido."), Length(max=120)],
    )
    telefono = StringField(
        "Teléfono",
        validators=[
            Optional(),
            Regexp(r"^\d{9}$", message="El teléfono debe tener 9 dígitos."),
        ],
    )
    password = PasswordField(
        "Contraseña",
        validators=[DataRequired(), validar_password_fuerte],
    )
    confirmar_password = PasswordField(
        "Confirmar contraseña",
        validators=[
            DataRequired(),
            EqualTo("password", message="Las contraseñas no coinciden."),
        ],
    )
    submit = SubmitField("Crear cuenta")

    def validate_email(self, field):
        """Evita enumeración de cuentas con mensaje genérico."""
        existente = Usuario.query.filter_by(email=field.data.lower().strip()).first()
        if existente:
            raise ValidationError("No fue posible completar el registro con estos datos.")


class LoginForm(FlaskForm):
    email = StringField("Correo electrónico", validators=[DataRequired(), Email()])
    password = PasswordField("Contraseña", validators=[DataRequired()])
    recordarme = BooleanField("Mantener sesión iniciada")
    submit = SubmitField("Ingresar")