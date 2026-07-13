# Stage 1: Build virtual environment and dependencies
FROM python:3.12-slim AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
RUN uv pip compile pyproject.toml -o requirements.txt && \
    uv pip install --system --no-cache -r requirements.txt

# Stage 2: Development stage
FROM python:3.12-slim AS dev

WORKDIR /app/backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Create a non-root user
RUN groupadd -g 1001 appgroup && \
    useradd -r -u 1001 -g appgroup appuser

COPY . .

RUN chown -R appuser:appgroup /app

# In development and local deployment with bind volumes, running as root avoids host volume permission issues.
# Production deployments should run as a non-root user.
# USER appuser

EXPOSE 8000

# Execute daphne for ASGI web server (or manage.py for local development command overrides)
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "mysite.asgi:application"]
