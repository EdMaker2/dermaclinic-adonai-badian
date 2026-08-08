# Dermaclinic Adonai Badián

Aplicación web de reserva de citas para el consultorio del Dr. Adonai Badián,
especialista en dermatología clínica, medicina estética y venereología.

Proyecto final del curso de Desarrollo de Aplicaciones Seguras (SSDLC) — Tecsup 2026-I.

**Autor:** Eduardo Ccama | Maria Pareja | Elizabeth Yanez | Enrique Aramburu

---

## 1. Descripción funcional

El sistema gestiona una única entidad de negocio: **citas médicas**. Cada paciente
se registra, inicia sesión y administra únicamente sus propias citas (crear,
consultar, reprogramar y cancelar), sin acceso a información de otros pacientes.

## 2. Stack tecnológico

| Componente | Tecnología |
|---|---|
| Backend | Python 3.13, Flask 3.1 (Application Factory + Blueprints) |
| ORM / Base de datos | SQLAlchemy + SQLite |
| Autenticación | Flask-Login, hashing scrypt (Werkzeug) |
| Formularios | Flask-WTF / WTForms, protección CSRF |
| Servidor WSGI | Gunicorn |
| Contenedorización | Docker, Docker Compose |
| Análisis estático | Bandit |

## 3. Cómo ejecutar el proyecto con Docker

### Requisitos previos

- Docker Desktop instalado y en ejecución.
- Un archivo `.env` en la raíz (ver `.env.example`).

### Pasos

1. Clonar o descomprimir el proyecto.
2. Crear el archivo `.env` a partir de la plantilla:
```bash
   cp .env.example .env
```
3. Generar una `SECRET_KEY` real y pegarla en `.env`:
```bash
   python -c "import secrets; print(secrets.token_hex(32))"
```
4. Levantar el entorno completo con un solo comando:
```bash
   docker-compose up --build
```
5. Abrir el navegador en `http://localhost:8000/`.

### Comandos útiles

```bash
# Ver el estado del contenedor
docker ps

# Confirmar que corre como usuario no-root
docker exec dermaclinic_web whoami

# Ver la agenda de citas de un día (herramienta interna, no expuesta en la web)
docker exec dermaclinic_web flask agenda --fecha 2026-08-11

# Ver logs en vivo
docker-compose logs -f web

# Detener el entorno
docker-compose down
```

## 4. Medidas de seguridad implementadas

| Control | Implementación |
|---|---|
| Anti-SQL Injection | ORM SQLAlchemy, cero concatenación de cadenas en consultas |
| Hashing de contraseñas | scrypt vía `generate_password_hash`, salt único por usuario |
| CSRF | Flask-WTF (`CSRFProtect`) en todos los formularios, incluida la cancelación de citas (POST, no GET) |
| XSS | Autoescape de Jinja2, sin uso de `|safe` sobre entrada de usuario |
| Control de acceso (Anti-IDOR) | Toda consulta de cita filtra por `user_id` mediante `_obtener_cita_propia_o_404` |
| Anti user-enumeration | Mensajes idénticos ante correo inexistente o contraseña incorrecta |
| Mitigación de fuerza bruta | Bloqueo temporal tras 5 intentos fallidos en 5 minutos |
| Cabeceras HTTP | CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy` |
| Cookies de sesión | `HttpOnly`, `SameSite=Lax`, `Secure` en producción |
| Gestión de secretos | Variables de entorno vía `python-dotenv`, nunca en el código fuente |
| Contenedor no-root | Usuario `appuser` sin privilegios (ver Dockerfile) |
| Páginas de error | 404/403/500 personalizadas, sin trazas técnicas expuestas |
| Análisis estático | Bandit — 0 hallazgos críticos (ver `bandit-report.txt`) |

## 5. Datos sensibles y privacidad

El campo "motivo de consulta" puede contener información de salud sensible
(especialmente en citas de venereología), tratada como dato sensible conforme
a la Ley N.º 29733 de Protección de Datos Personales del Perú. El acceso está
restringido exclusivamente al paciente propietario del registro.

## 6. URL pública desplegada

**Render:** https://dermaclinic-adonai-badian.onrender.com

> Nota: el servicio gratuito de Render usa sistema de archivos efímero. Los
> datos de SQLite pueden reiniciarse tras periodos de inactividad prolongados.
> Ver sección de despliegue para más detalle.

## 7. Estructura del proyecto

Proyecto_Final_SSDLC/
├── app/
│ ├── routes/ (blueprints: main, auth, citas)
│ ├── models/ (Usuario, Cita)
│ ├── forms/ (formularios WTForms)
│ ├── templates/
│ └── static/ (css, img)
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── requirements.txt
├── .env.example
└── README.md

## 8. Limitaciones conocidas

- El plan gratuito de Render no ofrece disco persistente; en un despliegue
  productivo real se recomienda migrar a PostgreSQL gestionado.
- La mitigación de fuerza bruta es en memoria del proceso; para producción a
  escala se recomienda un backend compartido (Redis + Flask-Limiter).