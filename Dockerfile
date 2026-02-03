# Use the official uv image with Python 3.11 preinstalled
FROM ghcr.io/astral-sh/uv:python3.10-bookworm-slim

# System deps required for building and running some Python packages (psycopg2, Pillow)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       libpq-dev \
       libjpeg-dev \
       zlib1g-dev \
       libgl1-mesa-glx libglib2.0-0 libsm6 libxrender1 libxext6 \
       libreoffice \
       tesseract-ocr tesseract-ocr-eng  tesseract-ocr-ara \
      fuse3 ca-certificates curl unzip \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://rclone.org/install.sh | bash

# Create mountpoint for attachments
RUN mkdir -p /opt/legal/media


COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]

WORKDIR /opt/legal

# Copy project metadata first to leverage Docker layer caching
COPY pyproject.toml uv.lock ./

# Create a virtual environment and install dependencies using uv (locked)
RUN uv sync --frozen --no-dev

# Copy the application source code
COPY . .

# Ensure the venv is on PATH for subsequent RUN/CMD
ENV PATH="/opt/legal/.venv/bin:${PATH}"

# Expose the development port
EXPOSE 8000

# Default command (overridden by docker-compose)
CMD ["bash", "-lc", "uv run uvicorn core.asgi:application --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]