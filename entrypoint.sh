#!/usr/bin/env bash
set -e

RUN_MODE="${RUN_MODE:-web}"
PORT="${PORT:-8000}"

echo "Starting in RUN_MODE=${RUN_MODE}"

if [ "$RUN_MODE" = "web" ]; then
  # -v 0 silences the harmless "Found another file with the destination path"
  # spam caused by overlapping admin/select2 assets across installed apps.
  python manage.py collectstatic --noinput -v 0 || true
  python manage.py migrate --noinput || true
fi

if [ "$RUN_MODE" = "worker" ]; then
  exec celery -A core worker -l info
elif [ "$RUN_MODE" = "beat" ]; then
  exec celery -A core beat -l info
else
  # web
  exec gunicorn core.asgi:application --bind 0.0.0.0:${PORT} -k uvicorn.workers.UvicornWorker --workers 3 --timeout 120
fi
