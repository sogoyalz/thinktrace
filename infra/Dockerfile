# The API and the worker: one image, two commands. docs/DEPLOYMENT.md says how to use it.
#
#   docker build -f infra/Dockerfile --build-arg SOURCE_COMMIT="$(git rev-parse HEAD)" -t thinktrace-api .
#   docker run ... thinktrace-api              the API, on port 8080
#   docker run ... thinktrace-api worker       background jobs
#   docker run ... thinktrace-api db upgrade   database migrations, before a new version starts
#
# It holds no settings, secrets or recordings. .dockerignore lists the only files that get in.

# Both images are pinned to exact contents; the tag is there for people.
FROM ghcr.io/astral-sh/uv:0.11.3@sha256:90bbb3c16635e9627f49eec6539f956d70746c409209041800a0280b93152823 AS uv
FROM python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
# The same folders as the repository: the code looks for content/ and packages/ beside apps/.
WORKDIR /app/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock ./
# SPEECH=1 adds speech to text (about 350 MB more). The model itself is never in the image.
ARG SPEECH=0
RUN uv sync --locked --no-default-groups --no-install-project $([ "$SPEECH" = 1 ] && echo --extra speech)
COPY apps/api/thinktrace_api ./thinktrace_api
RUN uv sync --locked --no-default-groups $([ "$SPEECH" = 1 ] && echo --extra speech)
COPY content /app/content
COPY packages/contracts /app/packages/contracts
COPY docs/automation/TRANSCRIPT_VERIFICATION.json /app/docs/automation/
COPY docs/audio/AUDIO_EXPANSION_STATUS.md /app/docs/audio/

# Only for scripts/rehearse.sh: stand-ins for the bucket and the e-mail server.
FROM build AS stand-ins
RUN uv sync --locked --group dev --group load
COPY apps/api/tests/smtp_server.py ./smtp_server.py
ENV PATH="/app/apps/api/.venv/bin:$PATH"

FROM base
# The worker checks and tidies recordings with ffmpeg.
RUN apt-get update -q \
  && apt-get install -qy --no-install-recommends ffmpeg \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin thinktrace
COPY --from=build /app /app
ENV PATH="/app/apps/api/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    API_HOST=0.0.0.0 API_PORT=8080
# Recorded with each content release, since there is no git in here to ask.
ARG SOURCE_COMMIT=""
ENV SOURCE_COMMIT=$SOURCE_COMMIT
WORKDIR /app
# Not root, and the code belongs to root, so the server cannot change it.
USER 10001
EXPOSE 8080
ENTRYPOINT ["thinktrace-api"]
CMD ["serve"]
