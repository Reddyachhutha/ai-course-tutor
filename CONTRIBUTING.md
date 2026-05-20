# Contributing Guide

Thanks for contributing to AI Course Tutor.

## Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv)
- Google API key (`GOOGLE_API_KEY` in `.env`)

## Setup

```bash
git clone https://github.com/anandmehak/Project-1-Education-EdTech---Generative-AI-Tutor-Adaptive-Learning-Platform.git
cd ai-course-tutor

cp .env.example .env
# Add GOOGLE_API_KEY to .env

uv sync
```

## Run locally

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

| URL | Use |
|-----|-----|
| http://localhost:8000 | Web UI |
| http://localhost:8000/docs | Swagger |
| http://localhost:8000/health | Health |

Use `.venv` with `uv` (not a separate `venv` folder) to avoid environment mismatch warnings.

## Tests

```bash
uv run python tests/test_week1_improved.py
uv run python -m unittest tests.test_quiz_endpoints -v
uv run python tests/test_week2_gemini.py   # requires API key; calls Gemini
```

## Project structure

```text
ai-course-tutor/
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── gemini_client.py
│   ├── models/schemas.py
│   ├── ingestion/          # pdf_parser, chunker, embedder, pipeline
│   ├── chat/               # retriever, generator, rag_chain, memory, quiz_generator
│   └── database/           # vector_store, quiz_store
├── frontend/               # Web UI
│   ├── index.html
│   ├── css/app.css
│   └── js/{api.js, app.js}
├── tests/
├── pyproject.toml          # Dependencies — run `uv sync` after changes
└── uv.lock
```

## Where to change things

| Change | File |
|--------|------|
| New API route | `backend/main.py` |
| Request/response shape | `backend/models/schemas.py` |
| PDF parsing | `backend/ingestion/pdf_parser.py` |
| Chunking | `backend/ingestion/chunker.py` |
| Embeddings | `backend/ingestion/embedder.py` |
| Vector DB | `backend/database/vector_store.py` |
| Chat / RAG | `backend/chat/rag_chain.py`, `generator.py` |
| Quizzes | `backend/chat/quiz_generator.py`, `database/quiz_store.py` |
| Web UI | `frontend/` |
| Dependencies | `pyproject.toml` then `uv sync` |

## Standards

- Type hints and docstrings on public functions
- Handle edge cases (empty input, API errors, missing uploads)
- Use `pathlib.Path` for paths
- Prefer `google-genai` (`backend/gemini_client.py`), not `google-generativeai`

## Branching

- `main` — stable
- `dev` — integration
- Feature branches: `feat/...`, `fix/...`

Open PRs into `dev`.

## Production run

```bash
uv run uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

See [INSTALLATION.md](INSTALLATION.md) for Docker and troubleshooting.
