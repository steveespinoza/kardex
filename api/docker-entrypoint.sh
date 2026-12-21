#!/bin/sh
# Aplica las migraciones pendientes y luego sirve la API con gunicorn.
set -e
flask --app wsgi db upgrade
exec gunicorn --bind 0.0.0.0:8000 --workers "${GUNICORN_WORKERS:-2}" --access-logfile - wsgi:app
