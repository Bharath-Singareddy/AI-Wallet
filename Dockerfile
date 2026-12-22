FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8765 \
    TESSERACT_CMD=/usr/bin/tesseract

WORKDIR /app

# Tesseract and its English language data run inside the Linux container.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 wallet \
    && useradd --uid 10001 --gid wallet --no-create-home --shell /usr/sbin/nologin wallet \
    && mkdir -p /app/data \
    && chown wallet:wallet /app/data

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY server.py receipt_tools.py ./
COPY static/ ./static/

USER wallet
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/api/health', timeout=3).close()"]

# Listen inside the container; Compose publishes only to the host loopback.
CMD ["python", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8765", "--no-proxy-headers", "--no-access-log", "--no-server-header"]
