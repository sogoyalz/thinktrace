# The website and the API in one container, for a free host (docs/HOSTING.md).
#
#   docker build -f infra/hosting/Dockerfile -t thinktrace-hosting .
#
# One address serves both, so the sign-in cookie works without a domain of one's own. The API's
# half is the same as infra/Dockerfile; change both together.
FROM ghcr.io/astral-sh/uv:0.11.3@sha256:90bbb3c16635e9627f49eec6539f956d70746c409209041800a0280b93152823 AS uv
FROM python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS base

# A copy of the program without the right to open low ports, which this one must not need.
FROM caddy:2-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0 AS caddy
RUN cp /usr/bin/caddy /caddy

FROM node:24-trixie-slim@sha256:fc3d17e5f2086c620cceb5410af6a7b1e44e6e3079865fbd991101784c896fe6 AS site
RUN npm install --global --silent pnpm@10.18.3
WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
RUN pnpm install --frozen-lockfile --filter @thinktrace/web
COPY packages/contracts packages/contracts
# The type check reads some of it.
COPY content content
COPY scripts/build-site.sh scripts/
COPY apps/web apps/web
# What the privacy notice names. Another host, or a plan that can send e-mail, sets its own: Render
# hands the environment's settings of the same names to the build.
ARG VITE_HOSTING="Render runs the server. Neon keeps the database and the files. Both are in the United States."
ARG VITE_EMAIL_SERVICE=none
# The bucket's address is not known here. start.sh puts it in place of this one.
RUN VITE_API_BASE_URL=same-origin \
    VITE_MEDIA_ORIGINS=https://bucket.invalid \
    VITE_HOSTING="$VITE_HOSTING" \
    VITE_EMAIL_SERVICE="$VITE_EMAIL_SERVICE" \
    bash scripts/build-site.sh /site
# Smaller copies of the files, made once here: the host's processor is slow.
RUN node -e 'const fs=require("fs"),z=require("zlib");for(const f of fs.readdirSync("/site",{recursive:true}))if(/\.(js|css|html|svg|json|wasm|zip|txt)$/.test(f)){const d=fs.readFileSync("/site/"+f);fs.writeFileSync(`/site/${f}.br`,z.brotliCompressSync(d,{params:{[z.constants.BROTLI_PARAM_QUALITY]:10}}));fs.writeFileSync(`/site/${f}.gz`,z.gzipSync(d,{level:9}))}'

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_NO_CACHE=1
WORKDIR /app/apps/api
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --locked --no-default-groups --no-install-project
COPY apps/api/thinktrace_api ./thinktrace_api
RUN uv sync --locked --no-default-groups
COPY content /app/content
COPY packages/contracts /app/packages/contracts
COPY docs/automation/TRANSCRIPT_VERIFICATION.json /app/docs/automation/
COPY docs/audio/AUDIO_EXPANSION_STATUS.md /app/docs/audio/
# So that a start can tell in one question whether the database has this content already.
RUN .venv/bin/thinktrace-api content-hash > /app/content-hash
COPY --from=site /site /site
COPY infra/rehearsal/check.py /app/infra/rehearsal/
RUN .venv/bin/python /app/infra/rehearsal/check.py --headers / > /site/headers.caddy \
  && mkdir /serve && mv /site/headers.caddy /serve/ && rm -r /app/infra

FROM base
RUN apt-get update -q \
  && apt-get install -qy --no-install-recommends ffmpeg \
  && rm -rf /var/lib/apt/lists/* \
  && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin thinktrace
COPY --from=caddy /caddy /usr/local/bin/caddy
COPY --from=build /app /app
COPY --from=build /site /site
COPY --from=build /serve /serve
COPY infra/hosting/Caddyfile infra/hosting/start.sh /serve/
ENV PATH="/app/apps/api/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    XDG_DATA_HOME=/tmp XDG_CONFIG_HOME=/tmp PORT=10000
WORKDIR /app
USER 10001
EXPOSE 10000
CMD ["bash", "/serve/start.sh"]
