#!/usr/bin/env bash
set -euo pipefail
python manage.py migrate --noinput
python manage.py shell < render_admin.py
unset INITIAL_ADMIN_PASSWORD
exec gunicorn core.wsgi:application --bind "0.0.0.0:${PORT}" --workers 1 --threads 2 --access-logfile -
