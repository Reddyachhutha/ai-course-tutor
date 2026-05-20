# Installation & Setup

## Recommended: uv

### 1. Install uv

```bash
pip install uv
```

### 2. Install project dependencies

```bash
cd ai-course-tutor
uv sync
```

Dependencies are defined only in **`pyproject.toml`** (locked in `uv.lock`). There is no `requirements.txt`.

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and set:

```bash
GOOGLE_API_KEY=your-api-key-here
```

Get a key from [Google AI Studio](https://aistudio.google.com/apikey).

### 4. Start the server

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

### 5. Open the app

| URL | Purpose |
|-----|---------|
| http://localhost:8000 | Web UI |
| http://localhost:8000/docs | Swagger API |
| http://localhost:8000/redoc | ReDoc |

---

## Alternative: pip + venv

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install .
cp .env.example .env
# Set GOOGLE_API_KEY

uvicorn backend.main:app --reload --port 8000
```

---

## Dependencies (`pyproject.toml`)

| Package | Purpose |
|---------|---------|
| fastapi | REST API |
| uvicorn[standard] | ASGI server |
| google-genai | Gemini LLM + embeddings |
| chromadb | Vector database |
| pydantic, pydantic-settings | Validation & config |
| langchain-text-splitters | Text chunking |
| pypdf2 | PDF parsing |
| python-multipart | File uploads |
| httpx | HTTP client |
| python-dotenv | `.env` loading |

---

## Verify installation

```bash
python --version    # 3.11+

uv run python -c "from google import genai; print('google-genai OK')"
uv run python -c "import chromadb; print('chromadb OK')"
uv run python -c "import fastapi; print('fastapi OK')"

uv run python tests/test_week1_improved.py
uv run python -m unittest tests.test_quiz_endpoints -v
```

Expected server startup:

```text
==============================
Config loaded successfully
...
QuizGenerator ready: Gemini Quiz Generation initialized
INFO:     Uvicorn running on http://127.0.0.1:8000
```

---

## Troubleshooting

### `GOOGLE_API_KEY not found`

Create `.env` from `.env.example` and set a valid key.

### `ModuleNotFoundError: google.genai`

```bash
uv sync --refresh
```

### Port 8000 in use

```bash
uv run uvicorn backend.main:app --reload --port 8001
```

### Quiz or chat returns “no relevant content”

Upload at least one PDF via the UI **Upload** tab or `POST /upload`.

### `VIRTUAL_ENV=venv` warning with uv

Use the project `.venv` from `uv sync`, or run without activating a separate `venv`:

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

### ChromaDB / empty knowledge base

`chroma_data/` is created automatically. Use `GET /stats` to confirm chunks after upload.

---

## Optional dev tools

```bash
pip install pytest black
black backend/ tests/
```

---

## Next steps

1. Upload a PDF (UI or `/upload`)
2. Chat at http://localhost:8000 or `POST /chat`
3. Generate a quiz (UI **Quiz** tab or `/quiz/generate`)

See [README.md](README.md) and [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md).
