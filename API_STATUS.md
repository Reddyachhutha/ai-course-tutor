# API Endpoint Status & Links

**Last updated:** May 2026  
**Web UI:** http://localhost:8000  
**Swagger:** http://localhost:8000/docs  
**ReDoc:** http://localhost:8000/redoc

All **14 API endpoints** are implemented. Use the **web UI** for upload, chat, quiz, and knowledge-base actions without curl.

---

## System

| Endpoint | Method | Status | Link |
|----------|--------|--------|------|
| / | GET | Working | [Web UI](http://localhost:8000) |
| /health | GET | Working | [health](http://localhost:8000/health) |

### System Health (API)| Endpoint | Method | Status | Link | Purpose |
|----------|--------|--------|------|---------|
| /health | GET | ✅ Working | [http://localhost:8000/health](http://localhost:8000/health) | Check API health & config |

---

## 📤 Ingestion (Upload PDFs)

| Endpoint | Method | Status | Link | Purpose |
|----------|--------|--------|------|---------|
| /upload | POST | ✅ Working | [Swagger /upload](http://localhost:8000/docs#/Ingestion/upload_pdf) | Upload PDF course material |

**How to Test:**
```bash
curl -X POST http://localhost:8000/upload \
  -F "file=@your_file.pdf"
```

---

## 📊 Knowledge Base Management

| Endpoint | Method | Status | Link | Purpose |
|----------|--------|--------|------|---------|
| /stats | GET | ✅ Working | [http://localhost:8000/stats](http://localhost:8000/stats) | View knowledge base stats |
| /inspect | GET | ✅ Working | [http://localhost:8000/inspect](http://localhost:8000/inspect) | Browse stored chunks |
| /reset | DELETE | ✅ Working | [Swagger /reset](http://localhost:8000/docs#/Knowledge%20Base/reset) | Clear vector database |

**Quick Test:**
```bash
# Get stats
curl http://localhost:8000/stats

# Inspect chunks (limit=5)
curl "http://localhost:8000/inspect?limit=5"

# Reset (clear all data)
curl -X DELETE http://localhost:8000/reset
```

---

## 💬 RAG Chat Endpoints

| Endpoint | Method | Status | Link | Purpose |
|----------|--------|--------|------|---------|
| /chat | POST | ✅ Working | [Swagger /chat](http://localhost:8000/docs#/RAG%20Chat/chat) | Ask questions from course material |
| /chat/history/{session_id} | GET | ✅ Working | [Swagger /chat/history](http://localhost:8000/docs#/RAG%20Chat/get_history) | Retrieve session history |
| /chat/history/{session_id} | DELETE | ✅ Working | [Swagger /chat/history](http://localhost:8000/docs#/RAG%20Chat/clear_history) | Clear session history |
| /chat/sessions | GET | ✅ Working | [Swagger /chat/sessions](http://localhost:8000/docs#/RAG%20Chat/get_sessions) | List all active sessions |

**Example Chat Request:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is photosynthesis?",
    "session_id": "student_001"
  }'
```

---

## 🎓 Quiz Endpoints

### ✅ Production Ready

| Endpoint | Method | Status | Link | Purpose |
|----------|--------|--------|------|---------|
| /quiz/generate | POST | ✅ Fully Working | [Swagger /quiz/generate](http://localhost:8000/docs#/Quiz/generate_quiz) | Generate custom quiz |
| /quiz/quick/{topic} | GET | ✅ Fully Working | [Swagger /quiz/quick](http://localhost:8000/docs#/Quiz/quick_quiz) | 5-question quick quiz |
| /quiz/adaptive | POST | ✅ Fully Working | [Swagger /quiz/adaptive](http://localhost:8000/docs#/Quiz/generate_adaptive_quiz) | Adaptive quiz by performance |
| /quiz/submit-answers | POST | ✅ Fully Working | [Swagger /quiz/submit-answers](http://localhost:8000/docs#/Quiz/submit_quiz) | Submit answers & get score |

| /quiz/grade-answer | POST | ✅ Fully Working | [Swagger /quiz/grade-answer](http://localhost:8000/docs#/Quiz/grade_single_answer) | Grade a single answer (MCQ, T/F, or short answer) |

---

## 📋 Quiz Endpoint Examples

### 1️⃣ Generate Full Quiz
**POST** `/quiz/generate`
```bash
curl -X POST http://localhost:8000/quiz/generate \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Photosynthesis",
    "num_questions": 5,
    "difficulty": "medium",
    "question_type": "mcq"
  }'
```

**Parameters:**
- `topic` (required): Topic name
- `num_questions` (1-10, default 5)
- `difficulty`: "easy" | "medium" | "hard"
- `question_type`: "mcq" | "true_false" | "short_answer" | "mixed"

---

### 2️⃣ Quick 5-Question Quiz
**GET** `/quiz/quick/{topic}`
```bash
# Easy difficulty (default is medium)
curl "http://localhost:8000/quiz/quick/Photosynthesis?difficulty=easy"
```

**Shortcut Link:**
- Easy: http://localhost:8000/quiz/quick/Photosynthesis?difficulty=easy
- Medium: http://localhost:8000/quiz/quick/Photosynthesis?difficulty=medium
- Hard: http://localhost:8000/quiz/quick/Photosynthesis?difficulty=hard

---

### 3️⃣ Adaptive Quiz
**POST** `/quiz/adaptive`
```bash
curl -X POST http://localhost:8000/quiz/adaptive \
  -H "Content-Type: application/json" \
  -d '{
    "recent_performance": [
      {"topic": "Photosynthesis", "score": 0.5},
      {"topic": "Cell Division", "score": 0.85},
      {"topic": "Photosynthesis", "score": 0.6}
    ]
  }'
```

**Logic:**
- Avg score < 50% → Easy difficulty
- Avg score 50-75% → Medium difficulty
- Avg score > 75% → Hard difficulty
- Targets weak topics (score < 70%)

---

### 4️⃣ Submit Quiz Answers
**POST** `/quiz/submit-answers`
```bash
curl -X POST http://localhost:8000/quiz/submit-answers \
  -H "Content-Type: application/json" \
  -d '{
    "quiz_id": "quiz_1716047483",
    "answers": {
      "1": "B",
      "2": "True",
      "3": "Short answer text",
      "4": "A",
      "5": "False"
    },
    "time_taken_seconds": 300
  }'
```

**Returns:**
- Total questions & correct answers
- Score percentage
- Performance level (excellent/good/fair/needs_improvement)
- Weak areas & strong areas

---

### 5️⃣ Grade Single Answer
**POST** `/quiz/grade-answer`
```bash
curl -X POST http://localhost:8000/quiz/grade-answer \
  -H "Content-Type: application/json" \
  -d '{
    "quiz_id": "quiz_1716047483",
    "question_id": 1,
    "student_answer": "B",
    "question_type": "mcq"
  }'
```

**Requires:** `quiz_id` from a prior `/quiz/generate`, `/quiz/quick`, or `/quiz/adaptive` call

---

## 🧪 Test All Endpoints

### Via Swagger UI (Recommended)
Open in browser: **http://localhost:8000/docs**

### Via ReDoc (Alternative)
Open in browser: **http://localhost:8000/redoc**

### Via CLI
```bash
# Health check
curl http://localhost:8000/health | jq

# Stats
curl http://localhost:8000/stats | jq

# Chat
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question":"Hello","session_id":"test"}' | jq

# Generate Quiz
curl -X POST http://localhost:8000/quiz/generate \
  -H "Content-Type: application/json" \
  -d '{"topic":"Biology","num_questions":3,"difficulty":"easy","question_type":"mcq"}' | jq
```

---

## Known notes

| Note | Detail |
|------|--------|
| `/quiz/generate` | Must be **POST**, not GET |
| Quiz persistence | Stored in SQLite `quiz_data.db` (survives restart) |
| `/favicon.ico` | Not implemented (harmless 404) |
| Empty knowledge base | Upload a PDF before chat/quiz |
---

## 📊 Complete Endpoint Summary

### By Category
- **System**: 1 endpoint ✅
- **Ingestion**: 1 endpoint ✅
- **Knowledge Base**: 3 endpoints ✅
- **RAG Chat**: 4 endpoints ✅
- **Quiz**: 5 endpoints ✅

### Total: 14 endpoints
- ✅ Production Ready: **14**

---

## 🚀 Quick Start Commands

```bash
# 1. Start server
uv run uvicorn backend.main:app --reload --port 8000

# 2. Check health
curl http://localhost:8000/health

# 3. Open Web UI or Swagger
# http://localhost:8000
# http://localhost:8000/docs

# 4. Generate a quiz (example)
curl -X POST http://localhost:8000/quiz/generate \
  -H "Content-Type: application/json" \
  -d '{"topic":"Your Topic","num_questions":5,"difficulty":"medium","question_type":"mcq"}'

# 5. Run tests
uv run python tests/test_week1_improved.py
uv run python -m unittest tests/test_quiz_endpoints.py
```

---

**All endpoints are fully functional.**

For detailed API documentation, see [QUIZ_API_REFERENCE.md](QUIZ_API_REFERENCE.md)
