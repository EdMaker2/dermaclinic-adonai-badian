#!/bin/sh
set -e

export FLASK_APP=wsgi.py

echo "Inicializando base de datos..."
flask init-db

echo "Iniciando Gunicorn..."
exec gunicorn --bind 0.0.0.0:8000 \
    --workers 3 \
    --access-logfile - \
    --error-logfile - \
    wsgi:app
