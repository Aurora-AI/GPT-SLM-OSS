FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
# Prefer poetry export when pyproject.toml exists to keep builds deterministic
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        libssl-dev \
        libffi-dev \
        libpq-dev \
        pkg-config \
        gcc \
        g++ \
        gfortran \
        libblas-dev \
        liblapack-dev \
        libxml2-dev \
        libxslt1-dev \
        libgeos-dev \
    && rm -rf /var/lib/apt/lists/* && \
    if [ -f pyproject.toml ]; then \
            pip install poetry && \
            poetry export -f requirements.txt --without-hashes --output /tmp/requirements.txt || true && \
            pip install --no-cache-dir -r /tmp/requirements.txt; \
        elif [ -f requirements.txt ]; then \
            pip install --no-cache-dir -r requirements.txt; \
        fi
