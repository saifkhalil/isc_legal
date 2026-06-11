# syntax=docker/dockerfile:1

FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000

WORKDIR /app

# System deps (Postgres + build tools + gettext for translations)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    gettext \
    libreoffice \
    libreoffice-writer \
    libreoffice-calc \
    libreoffice-impress \
    tesseract-ocr \
    tesseract-ocr-ara \
    tesseract-ocr-eng \
    fontconfig \
    fonts-dejavu \
    fonts-liberation \
  && rm -rf /var/lib/apt/lists/*

# Create non-root user (recommended for ECS)
RUN useradd -m appuser

# Install Python dependencies first (better caching)
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r /app/requirements.txt

# Copy project
COPY . /app

# Compile translation catalogs (.po -> .mo) at build time
RUN python manage.py compilemessages 2>/dev/null || true

# Make sure entrypoint is executable
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh \
 && chown -R appuser:appuser /app /entrypoint.sh \
 && find /app/locale -type d -exec chmod 775 {} \; \
 && find /app/locale -type f \( -name '*.po' -o -name '*.mo' \) -exec chmod 664 {} \;

USER appuser

EXPOSE 8000

# Default: run web
CMD ["/entrypoint.sh"]
