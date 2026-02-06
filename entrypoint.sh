#!/bin/bash
set -e

echo "==> Running database migrations..."
uv run python manage.py migrate --noinput

echo "==> Collecting static files..."
uv run python manage.py collectstatic --noinput

echo "==> Starting application server..."
exec uv run uvicorn core.asgi:application --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'
