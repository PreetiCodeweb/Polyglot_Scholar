# Polyglot Scholar

Polyglot Scholar is a multilingual research-paper workspace. Ask a question in Hindi, Spanish, Chinese, English, or another language. The app detects the language, searches scholarly sources, translates papers into English working copies, writes a cited brief in your language, and opens a reading guide for any paper in the library.

## Live links

- Website: [https://polyglot-scholar.onrender.com](https://polyglot-scholar.onrender.com)
- Health check: [https://polyglot-scholar.onrender.com/api/health](https://polyglot-scholar.onrender.com/api/health)
- API docs: [https://polyglot-scholar.onrender.com/docs](https://polyglot-scholar.onrender.com/docs)
- GitHub: [https://github.com/PreetiCodeweb/Polyglot_Scholar](https://github.com/PreetiCodeweb/Polyglot_Scholar)
- Render web service: [https://dashboard.render.com/web/srv-dcojvsbtqb8s7382qljg](https://dashboard.render.com/web/srv-dcojvsbtqb8s7382qljg)
- Render Postgres: [https://dashboard.render.com/d/dpg-dcojo9cipgvc73fo002g-a](https://dashboard.render.com/d/dpg-dcojo9cipgvc73fo002g-a)

The free Render web service sleeps after 15 idle minutes and can take about a minute to wake.

The repository includes five sample papers for Render testing: Spanish, Hindi, Chinese, and two English arXiv papers. After deploy they appear in the Library.

## Features

- Detects the query language and translates non-English questions before search.
- Searches arXiv, OpenAlex, Semantic Scholar, and Unpaywall, then imports open-access PDFs.
- Parses PDFs, renders page images, and organizes sections and references.
- Translates papers into English while keeping citations, numbers, and math in place.
- Writes a cited brief in the user's language and exports PDF or DOCX literature reports.
- Opens a reading guide: select a passage, see what that section is doing, and read the English translation.

## Repository layout

```text
polyglot-scholar/
├── apps/
│   ├── api/                 FastAPI app and background worker
│   └── web/                 React interface
├── packages/polyglot/       Search, ingest, translation, retrieval, synthesis, guide
├── tools/                   PDF parse, render, and organize helpers
├── papers/                  Sample papers and runtime paper folders
├── tests/
├── Dockerfile               Single-container public host image
├── docker-compose.yml       Local Postgres, Redis, API, worker, and web UI
├── requirements.txt
├── requirements-polyglot.txt
├── requirements-host.txt
└── LICENSE
```

A finished paper directory looks like this:

```text
papers/<paper_id>/
├── <paper>.pdf
└── metadata/
    ├── page/
    ├── paper/
    └── guide/
```

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-polyglot.txt
cp .env.example .env
uvicorn apps.api.main:app --reload --port 8000
```

In another terminal:

```bash
cd apps/web
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

SQLite is used when `DATABASE_URL` is unset. For PostgreSQL and Redis, set those values in `.env`. If Redis is running, start the worker in another terminal:

```bash
python apps/api/worker.py
```

If a hosted translator is unavailable, install Argos language packages and keep `ARGOS_CHUNK_TYPE=MINISBD` so the local model can translate queries, papers, and briefs.

## Docker Compose

```bash
docker compose up --build
```

Open `http://127.0.0.1:8080`.

## Single-container host

The root `Dockerfile` builds the web app and serves it from FastAPI. It stores papers in SQLite and can translate through public LibreTranslate mirrors:

```bash
docker build -t polyglot-scholar-host .
docker run --rm -p 8000:8000 -e PORT=8000 polyglot-scholar-host
```

## Tools

| Tool | Usage |
|---|---|
| [`tools/api_mathpix.py`](tools/api_mathpix.py) | Parse a PDF to markdown via Mathpix |
| [`tools/api_mineru.py`](tools/api_mineru.py) | MinerU fallback parser |
| [`tools/organize_paper.py`](tools/organize_paper.py) | Build `full.md`, `references.json`, and `sections/` |
| [`tools/pdf_render.py`](tools/pdf_render.py) | Render PDF pages to PNGs |

## Environment

Copy [`.env.example`](.env.example) to `.env`. Do not commit `.env`.

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | SQLite by default, or PostgreSQL |
| `REDIS_URL` | Optional cache and job queue |
| `CORS_ORIGINS` | Allowed browser origins |
| `UNPAYWALL_EMAIL` / `OPENALEX_MAILTO` | Contact email for scholarly APIs |
| `SEMANTIC_SCHOLAR_API_KEY` | Optional Semantic Scholar key |
| `LIBRETRANSLATE_URL` | Optional LibreTranslate endpoint |
| `OPENAI_API_KEY` | Optional model for translation and briefs |
| `MATHPIX_APP_ID` / `MATHPIX_APP_KEY` | Optional Mathpix PDF parser |
| `MINERU_API_TOKEN` | Optional MinerU PDF parser |

This repository does not ship API keys.

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

Released under the [MIT License](LICENSE).
