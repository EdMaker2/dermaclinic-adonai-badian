"""Comandos CLI para gestión de la base de datos y herramientas internas."""
import click
from flask.cli import with_appcontext

from .extensions import db


def registrar_comandos(app):
    app.cli.add_command(init_db)
    app.cli.add_command(reset_db)
    app.cli.add_command(agenda)


@click.command("init-db")
@with_appcontext
def init_db():
    """Crea las tablas si no existen."""
    from . import models  # noqa: F401  (registra los modelos en el metadata)
    db.create_all()
    click.echo("Base de datos inicializada correctamente.")


@click.command("reset-db")
@with_appcontext
def reset_db():
    """Elimina y recrea las tablas. Solo para desarrollo."""
    from . import models  # noqa: F401
    db.drop_all()
    db.create_all()
    click.echo("Base de datos reiniciada.")


@click.command("agenda")
@click.option("--fecha", default=None, help="Fecha AAAA-MM-DD. Por defecto: hoy.")
@with_appcontext
def agenda(fecha):
    """Muestra la agenda de citas de un día (herramienta interna, no expuesta en la web)."""
    from datetime import date
    from .models import Cita

    dia = date.fromisoformat(fecha) if fecha else date.today()

    citas = (
        Cita.query.filter_by(fecha=dia)
        .filter(Cita.estado.in_(("programada", "reprogramada")))
        .order_by(Cita.hora)
        .all()
    )

    click.echo(f"\nAgenda del {dia.isoformat()}")
    click.echo("-" * 50)
    if not citas:
        click.echo("Sin citas programadas.")
    for c in citas:
        click.echo(
            f"{c.hora}  {c.paciente.nombre_completo:<30} {c.tipo_legible}"
        )
    click.echo("-" * 50)
    click.echo(f"Total: {len(citas)} cita(s)\n")