# Quick Start

Get the AI Course Tutor running in under 2 minutes.

## 1. Install

```bash
cd ai-course-tutor
cp .env.example .env
# Set GOOGLE_API_KEY in .env

uv sync
```

## 2. Run

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

## 3. Use the web UI

Open **http://localhost:8000**

| Tab | Action |
|-----|--------|
| **Upload PDF** | Add course material |
| **Chat** | Ask questions (syllabus-only answers) |
| **Quiz** | Generate → answer → submit |
| **Knowledge Base** | Inspect chunks or reset DB |
| **Dashboard** | Health and document count |

## 4. Or use the API

- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Minimal API flow

```bash
# Upload
curl -X POST http://localhost:8000/upload -F "file=@course.pdf"

# Chat
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"What topics are covered?","session_id":"student_001"}'

# Quiz
curl -X POST http://localhost:8000/quiz/generate \
  -H "Content-Type: application/json" \
  -d '{"topic":"Chapter 1","num_questions":3,"difficulty":"medium","question_type":"mcq"}'
```

## 5. Run tests

```bash
uv run python tests/test_week1_improved.py
uv run python -m unittest tests.test_quiz_endpoints -v
```

## More docs

- [README.md](README.md) — Overview
- [INSTALLATION.md](INSTALLATION.md) — Full setup & troubleshooting
- [QUIZ_API_REFERENCE.md](QUIZ_API_REFERENCE.md) — Quiz endpoints
- [API_STATUS.md](API_STATUS.md) — All endpoints with examples
