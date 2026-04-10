# Use Microsoft's official Playwright Python image.
# It pre-installs all system dependencies needed by Chromium (fonts, libs, etc.)
FROM mcr.microsoft.com/playwright/python:v1.44.0-jammy

WORKDIR /app

# Install Python dependencies first (layer cache-friendly)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright Chromium browser
RUN playwright install chromium

# Copy application source
COPY app/ ./app/

# Cloud Run injects PORT at runtime; default to 8080
ENV PORT=8080
ENV PYTHONUNBUFFERED=1

# 1 worker (one Chromium per instance) + 8 threads (for concurrent fast intents)
# 120s timeout accommodates full Playwright cart-fill runs
CMD exec gunicorn \
    --bind "0.0.0.0:${PORT}" \
    --workers 1 \
    --threads 8 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    "app:create_app()"
