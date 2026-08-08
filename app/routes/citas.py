"""Blueprint del CRUD de citas. Cada consulta filtra por el usuario en sesión."""
from datetime import date

from flask import Blueprint, render_template, redirect, url_for, flash, current_app, abort
from flask_login import login_required, current_user

from ..extensions import db
from ..forms import CitaForm, CancelarCitaForm
from ..models import Cita

citas_bp = Blueprint("citas", __name__, url_prefix="/citas")


def _horario_disponible(fecha, hora, excluir_cita_id=None):
    """Un mismo horario no puede tener dos citas activas (de cualquier paciente).

    El Dr. Badián atiende una sola consulta a la vez, así que la
    disponibilidad se evalúa contra TODAS las citas activas, no solo
    las del usuario actual.
    """
    query = Cita.query.filter(
        Cita.fecha == fecha,
        Cita.hora == hora,
        Cita.estado.in_(("programada", "reprogramada")),
    )
    if excluir_cita_id is not None:
        query = query.filter(Cita.id != excluir_cita_id)
    return query.first() is None


def _obtener_cita_propia_o_404(cita_id):
    """Control de acceso central: recupera la cita SOLO si pertenece
    al usuario autenticado. Si no existe o pertenece a otro paciente,
    responde 404 (no 403), para no revelar que el registro existe.
    """
    cita = db.session.get(Cita, cita_id)
    if cita is None or not cita.pertenece_a(current_user.id):
        current_app.logger.warning(
            "Intento de acceso a cita ajena o inexistente: cita_id=%s user_id=%s",
            cita_id, current_user.id,
        )
        abort(404)
    return cita


@citas_bp.route("/")
@login_required
def lista():
    proximas = (
        Cita.query.filter_by(user_id=current_user.id)
        .filter(Cita.fecha >= date.today())
        .filter(Cita.estado.in_(("programada", "reprogramada")))
        .order_by(Cita.fecha.asc(), Cita.hora.asc())
        .all()
    )
    historial = (
        Cita.query.filter_by(user_id=current_user.id)
        .filter(
            db.or_(
                Cita.fecha < date.today(),
                Cita.estado.in_(("cancelada", "atendida")),
            )
        )
        .order_by(Cita.fecha.desc(), Cita.hora.desc())
        .all()
    )
    return render_template("citas/lista.html", proximas=proximas, historial=historial)


@citas_bp.route("/nueva", methods=["GET", "POST"])
@login_required
def nueva():
    form = CitaForm()
    if form.validate_on_submit():
        if not _horario_disponible(form.fecha.data, form.hora.data):
            flash("Ese horario ya no está disponible. Elija otro.", "warning")
            return render_template("citas/formulario.html", form=form, modo="crear")

        cita = Cita(
            user_id=current_user.id,
            tipo_consulta=form.tipo_consulta.data,
            fecha=form.fecha.data,
            hora=form.hora.data,
            motivo=form.motivo.data.strip() if form.motivo.data else None,
        )
        db.session.add(cita)
        db.session.commit()
        current_app.logger.info(
            "Cita creada: id=%s user_id=%s fecha=%s hora=%s",
            cita.id, current_user.id, cita.fecha, cita.hora,
        )
        flash("Cita registrada correctamente.", "success")
        return redirect(url_for("citas.lista"))

    return render_template("citas/formulario.html", form=form, modo="crear")


@citas_bp.route("/<int:cita_id>/editar", methods=["GET", "POST"])
@login_required
def editar(cita_id):
    cita = _obtener_cita_propia_o_404(cita_id)

    if not cita.es_editable:
        flash("Esta cita ya no puede modificarse.", "warning")
        return redirect(url_for("citas.lista"))

    form = CitaForm(obj=cita)
    if form.validate_on_submit():
        if not _horario_disponible(form.fecha.data, form.hora.data, excluir_cita_id=cita.id):
            flash("Ese horario ya no está disponible. Elija otro.", "warning")
            return render_template("citas/formulario.html", form=form, modo="editar", cita=cita)

        cita.tipo_consulta = form.tipo_consulta.data
        cita.fecha = form.fecha.data
        cita.hora = form.hora.data
        cita.motivo = form.motivo.data.strip() if form.motivo.data else None
        cita.estado = "reprogramada"
        db.session.commit()

        current_app.logger.info("Cita reprogramada: id=%s user_id=%s", cita.id, current_user.id)
        flash("Cita actualizada correctamente.", "success")
        return redirect(url_for("citas.lista"))

    if form.errors == {}:
        form.fecha.data = cita.fecha.isoformat()

    return render_template("citas/formulario.html", form=form, modo="editar", cita=cita)


@citas_bp.route("/<int:cita_id>/cancelar", methods=["POST"])
@login_required
def cancelar(cita_id):
    """Solo POST. Un GET aquí sería vulnerable a CSRF y viola la
    semántica HTTP (una acción destructiva no debe ser idempotente-libre
    vía enlace). El formulario CancelarCitaForm aporta el token CSRF.
    """
    cita = _obtener_cita_propia_o_404(cita_id)
    form = CancelarCitaForm()

    if not form.validate_on_submit():
        flash("No se pudo procesar la solicitud.", "danger")
        return redirect(url_for("citas.lista"))

    if cita.es_pasada:
        flash("No es posible cancelar una cita ya pasada.", "warning")
        return redirect(url_for("citas.lista"))

    cita.estado = "cancelada"
    db.session.commit()
    current_app.logger.info("Cita cancelada: id=%s user_id=%s", cita.id, current_user.id)
    flash("Cita cancelada.", "info")
    return redirect(url_for("citas.lista"))