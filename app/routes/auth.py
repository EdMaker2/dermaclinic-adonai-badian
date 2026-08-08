"""Blueprint de autenticación: registro, login, logout."""
import time
from collections import defaultdict

from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user

from ..extensions import db
from ..forms import RegistroForm, LoginForm
from ..models import Usuario

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

# --------------------------------------------------------------------
# Mitigación básica de fuerza bruta (en memoria, por proceso).
# Limitación conocida: se reinicia si el proceso reinicia y no es
# distribuida entre múltiples workers. Documentar en el DADS como
# alcance aceptado para el proyecto académico; en producción real
# se recomendaría Redis o Flask-Limiter con backend compartido.
# --------------------------------------------------------------------
_intentos_fallidos = defaultdict(list)
MAX_INTENTOS = 5
VENTANA_SEGUNDOS = 300  # 5 minutos


def _registrar_intento_fallido(email):
    ahora = time.time()
    _intentos_fallidos[email] = [
        t for t in _intentos_fallidos[email] if ahora - t < VENTANA_SEGUNDOS
    ]
    _intentos_fallidos[email].append(ahora)


def _cuenta_bloqueada(email):
    ahora = time.time()
    _intentos_fallidos[email] = [
        t for t in _intentos_fallidos[email] if ahora - t < VENTANA_SEGUNDOS
    ]
    return len(_intentos_fallidos[email]) >= MAX_INTENTOS


def _limpiar_intentos(email):
    _intentos_fallidos.pop(email, None)


@auth_bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("citas.lista"))

    form = RegistroForm()
    if form.validate_on_submit():
        usuario = Usuario(
            nombre_completo=form.nombre_completo.data.strip(),
            email=form.email.data.lower().strip(),
            telefono=form.telefono.data.strip() if form.telefono.data else None,
        )
        usuario.set_password(form.password.data)
        db.session.add(usuario)
        db.session.commit()

        current_app.logger.info("Registro exitoso para nuevo paciente id=%s", usuario.id)
        flash("Cuenta creada correctamente. Ya puede iniciar sesión.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/registro.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("citas.lista"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()

        if _cuenta_bloqueada(email):
            current_app.logger.warning("Login bloqueado por intentos excesivos: %s", email)
            flash(
                "Demasiados intentos fallidos. Intente nuevamente en unos minutos.",
                "danger",
            )
            return render_template("auth/login.html", form=form)

        usuario = Usuario.query.filter_by(email=email).first()

        # Mensaje idéntico exista o no la cuenta, y aunque la contraseña
        # sea incorrecta: evita que un atacante distinga "correo no
        # registrado" de "contraseña incorrecta" (anti user-enumeration).
        credenciales_validas = usuario is not None and usuario.check_password(form.password.data)

        if credenciales_validas and usuario.activo:
            _limpiar_intentos(email)
            login_user(usuario, remember=form.recordarme.data)
            current_app.logger.info("Login exitoso: usuario id=%s", usuario.id)
            siguiente = request.args.get("next")
            return redirect(siguiente or url_for("citas.lista"))

        _registrar_intento_fallido(email)
        current_app.logger.warning("Intento de login fallido para: %s", email)
        flash("Correo o contraseña incorrectos.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    current_app.logger.info("Logout: usuario id=%s", current_user.id)
    logout_user()
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("main.index"))