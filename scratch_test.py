from app import create_app
from app.forms.auth_forms import validar_password_fuerte

app = create_app()

class Campo:
    def __init__(self, data):
        self.data = data

with app.app_context():
    try:
        validar_password_fuerte(None, Campo("abc123"))
    except Exception as e:
        print("Rechazada:", e)
    else:
        print("ERROR: la contraseña débil no fue rechazada")

    # contraseña que sí cumple la política
    try:
        validar_password_fuerte(None, Campo("MiClaveSegura2026!"))
        print("Aceptada correctamente: MiClaveSegura2026!")
    except Exception as e:
        print("ERROR inesperado:", e)
