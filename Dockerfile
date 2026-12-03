FROM python:3.12.12-slim-bookworm AS build

ENV POETRY_VERSION=2.3.4 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /workspace
RUN pip install --no-cache-dir "poetry==${POETRY_VERSION}"
COPY pyproject.toml poetry.lock README.md ./
COPY src ./src
COPY alembic.ini ./
COPY migrations ./migrations
COPY pipelines ./pipelines
RUN poetry sync --only main

FROM python:3.12.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    PATH="/workspace/.venv/bin:${PATH}" \
    HOME=/home/dataops

RUN apt-get update \
    && apt-get install --no-install-recommends -y openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system dataops \
    && useradd --system --gid dataops --create-home --home-dir /home/dataops dataops

ARG DATAOPS_UID=1000
ARG DATAOPS_GID=1000
RUN groupmod --gid "${DATAOPS_GID}" dataops \
    && usermod --uid "${DATAOPS_UID}" --gid "${DATAOPS_GID}" dataops

COPY --from=build /workspace/.venv /workspace/.venv
COPY --from=build /workspace/src /workspace/src
COPY --from=build /workspace/alembic.ini /workspace/alembic.ini
COPY --from=build /workspace/migrations /workspace/migrations
COPY --from=build /workspace/pipelines /workspace/pipelines
RUN mkdir -p /workspace/data \
    && chown -R dataops:dataops /workspace /home/dataops

WORKDIR /workspace
USER dataops:dataops
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["dataops-ai", "--version"]
ENTRYPOINT ["dataops-ai"]
CMD ["--version"]
