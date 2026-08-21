# ---- Build stage -----------------------------------------------------
FROM python:alpine AS builder

# Build deps needed to compile cryptography / pyspnego / etc on musl
RUN apk add --no-cache \
    build-base \
    libffi-dev \
    openssl-dev \
    cargo \
    rust

WORKDIR /build

COPY requirements.txt .
RUN python -m venv /venv \
    && /venv/bin/pip install --no-cache-dir --upgrade pip \
    && /venv/bin/pip install --no-cache-dir -r requirements.txt

# ---- Runtime stage -----------------------------------------------------
FROM python:alpine AS runtime

# Runtime-only shared libs (no compilers) needed by cryptography/openssl
RUN apk add --no-cache libffi openssl \
    && addgroup -S django && adduser -S django -G django

ENV VIRTUAL_ENV=/venv \
    PATH="/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=hyperignition.settings

COPY --from=builder /venv /venv

WORKDIR /app
COPY . .

# Bakes CSS/static assets into the image at build time, so nothing needs
# to be fetched or generated at runtime.
RUN python manage.py collectstatic --noinput

RUN chown -R django:django /app
USER django

EXPOSE 8000

CMD ["gunicorn", "hyperignition.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
