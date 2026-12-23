# uv is only used at build time and does not end up in the final image (pinned by version and digest)
FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

# Base image
FROM docker.io/library/python:3.14-slim

# Prevents Python from writing pyc files & unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_CACHE=1 \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install dependencies exactly as locked in uv.lock (hashes are always verified):
#   --locked  fail if uv.lock does not match pyproject.toml
#   --no-build  only prebuilt wheels, never run setup scripts
RUN --mount=from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project --no-build

# Copy only what the bot needs at runtime
COPY boty.py models.py utils.py view_manager.py module_scraper.py ./
COPY extensions/ extensions/
COPY modals/ modals/
COPY transformers/ transformers/
COPY views/ views/

# Run as an unprivileged user
RUN useradd --uid 1000 --no-create-home --shell /usr/sbin/nologin boty
USER boty

# Start the bot
CMD ["python", "boty.py"]
