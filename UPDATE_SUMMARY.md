# Project Status Summary

Current state of **AI Course Tutor** (May 2026).

## What the project includes

| Area | Status |
|------|--------|
| PDF ingestion (parse → chunk → embed → ChromaDB) | Complete |
| RAG chat with session memory | Complete |
| Quiz generation, submit, grade, adaptive | Complete |
| Web UI at `/` | Complete |
| API docs at `/docs` | Complete |
| Unit tests (pipeline + quiz endpoints) | Complete |

## Tech highlights

- **Dependencies:** `pyproject.toml` + `uv.lock` only (no `requirements.txt`)
- **Gemini SDK:** `google-genai` via `backend/gemini_client.py`
- **Models:** `gemini-3-flash-preview` (LLM), `models/gemini-embedding-001` (768-dim)
- **Storage:** `chroma_data/` (vectors), `quiz_data.db` (quizzes), `temp_uploads/` (temp PDFs)

## How to run

```bash
cp .env.example .env   # set GOOGLE_API_KEY
uv sync
uv run uvicorn backend.main:app --reload --port 8000
```

- UI: http://localhost:8000  
- API: http://localhost:8000/docs  

## Key files

| Path | Role |
|------|------|
| `backend/main.py` | FastAPI routes + UI static mount |
| `backend/gemini_client.py` | Shared Gen AI client |
| `backend/chat/quiz_generator.py` | Quiz generation & AI grading |
| `backend/database/quiz_store.py` | SQLite quiz persistence |
| `frontend/` | Web UI |
| `pyproject.toml` | Dependencies |

## Documentation index

| File | Purpose |
|------|---------|
| [README.md](README.md) | Main project readme |
| [QUICKSTART.md](QUICKSTART.md) | 2-minute start guide |
| [INSTALLATION.md](INSTALLATION.md) | Setup & troubleshooting |
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | Architecture |
| [API_STATUS.md](API_STATUS.md) | Endpoint reference |
| [QUIZ_API_REFERENCE.md](QUIZ_API_REFERENCE.md) | Quiz API details |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contributor guide |

## Recent improvements

- Migrated from deprecated `google.generativeai` to `google-genai`
- Implemented `/quiz/grade-answer` with `quiz_id`
- SQLite quiz storage (`quiz_data.db`)
- Full web UI (`frontend/`)
- Consolidated dependencies into `pyproject.toml`
- Added MIT `LICENSE`
- Updated tests for 768-dim Gemini embeddings

## Roadmap

- **Week 1–2:** Ingestion + RAG chat — done  
- **Week 3:** Quiz + web UI — done  
- **Week 4:** TBD  

See [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) for architecture and flows.
