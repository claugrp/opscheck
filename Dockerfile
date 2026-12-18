# OpsCheck en contenedor: API + panel en el puerto 8000.
# La base SQLite vive en /data (volumen) para que sobreviva al contenedor.
FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir . \
    && useradd --create-home opscheck \
    && mkdir -p /data && chown opscheck:opscheck /data

USER opscheck
ENV OPSCHECK_DB=/data/opscheck.db
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/salud')"
CMD ["uvicorn", "opscheck.api:app", "--host", "0.0.0.0", "--port", "8000"]
