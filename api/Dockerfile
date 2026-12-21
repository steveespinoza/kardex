FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dependencias primero, para aprovechar la caché de capas.
COPY pyproject.toml ./
COPY app ./app
RUN pip install .

COPY migrations ./migrations
COPY wsgi.py docker-entrypoint.sh ./
RUN chmod +x docker-entrypoint.sh \
    && useradd --create-home --uid 1000 kardex
USER kardex

EXPOSE 8000
ENTRYPOINT ["./docker-entrypoint.sh"]
