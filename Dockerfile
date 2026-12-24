FROM node:22-alpine AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json* ./
RUN npm install
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-host.txt ./
RUN pip install --no-cache-dir -r requirements-host.txt

COPY . .
COPY --from=web /web/dist /app/apps/web/dist

ENV PYTHONPATH=/app
ENV POLYGLOT_ASYNC_JOBS=0
ENV POLYGLOT_PUBLIC_TRANSLATE=1
ENV LIBRETRANSLATE_URL=https://translate.adminforge.de
ENV AUTO_IMPORT_LIMIT=2
ENV ARGOS_CHUNK_TYPE=MINISBD
EXPOSE 8000
CMD ["sh", "-c", "uvicorn apps.api.main:app --host 0.0.0.0 --port ${PORT:-${APP_PORT:-8000}} --timeout-keep-alive 75"]
