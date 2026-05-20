# Quiz API Quick Reference

## Quick start

### 1. Start server
```bash
uv sync
uv run uvicorn backend.main:app --reload --port 8000
```

### 2. Upload PDF
- **Web UI:** http://localhost:8000 → **Upload PDF** tab  
- **API:** http://localhost:8000/docs → `POST /upload`

### 3. Generate Quiz
```bash
curl -X POST "http://localhost:8000/quiz/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "Your PDF Topic",
    "num_questions": 5,
    "difficulty": "medium",
    "question_type": "mcq"
  }'
```

---

## 📚 All Quiz Endpoints

### 1. **POST /quiz/generate** - Full Quiz Generation
Create custom quiz with all options.

**Parameters:**
- `topic` (string, required) - Topic to quiz on
- `num_questions` (1-10, default: 5) - Number of questions
- `difficulty` ("easy"|"medium"|"hard", default: "medium")
- `question_type` ("mcq"|"true_false"|"short_answer"|"mixed", default: "mcq")

**Example:**
```bash
POST /quiz/generate
{
  "topic": "Chapter 3: Photosynthesis",
  "num_questions": 5,
  "difficulty": "medium",
  "question_type": "mcq"
}
```

**Response:**
```json
{
  "status": "success",
  "quiz_id": "quiz_1716047483",
  "topic": "Chapter 3: Photosynthesis",
  "difficulty": "medium",
  "question_type": "mcq",
  "num_questions": 5,
  "questions": [
    {
      "id": 1,
      "question": "What is photosynthesis?",
      "type": "mcq",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "correct_answer": "B",
      "explanation": "...",
      "difficulty": "medium",
      "bloom_level": "understand"
    }
  ],
  "sources": ["filename.pdf"],
  "instructions": "Select the correct option...",
  "timing": {
    "retrieval_seconds": 0.45,
    "generation_seconds": 2.15,
    "total_seconds": 2.60
  },
  "timestamp": "2026-05-18T16:30:00Z"
}
```

---

### 2. **GET /quiz/quick/{topic}** - Fast 5-Question MCQ
Instant 5-question quiz.

**Parameters:**
- `topic` (string, required) - Topic name
- `difficulty` (query, optional) - "easy", "medium", "hard"

**Example:**
```bash
GET /quiz/quick/Photosynthesis?difficulty=medium
```

**Response:** Same as `/quiz/generate`

---

### 3. **POST /quiz/adaptive** - Smart Adaptive Quiz
Auto-generates quiz based on student's weak areas.

**How it works:**
1. Analyzes recent performance
2. Finds low-scoring topics (score < 70%)
3. Sets difficulty automatically
4. Focuses on improvement areas

**Parameters:**
- `recent_performance` (array, required) - List of recent quiz results

**Example:**
```bash
POST /quiz/adaptive
{
  "recent_performance": [
    {
      "topic": "Photosynthesis",
      "score": 0.6,
      "timestamp": "2026-05-18T10:00:00Z"
    },
    {
      "topic": "Respiration",
      "score": 0.8,
      "timestamp": "2026-05-18T11:00:00Z"
    },
    {
      "topic": "Photosynthesis",
      "score": 0.65,
      "timestamp": "2026-05-18T12:00:00Z"
    }
  ]
}
```

**Difficulty Selection Logic:**
```
Average Score < 50%  → Easy difficulty
Average Score 50-75% → Medium difficulty
Average Score > 75%  → Hard difficulty
```

**Response:** Same as `/quiz/generate` but focused on weak areas

---

### 4. **POST /quiz/submit-answers** - Grade Quiz
Submit answers and get immediate feedback.

**Parameters:**
- `quiz_id` (string, required) - Quiz ID from quiz generation
- `answers` (object, required) - Map of question_id to answer
- `time_taken_seconds` (number, optional) - How long student took

**Example:**
```bash
POST /quiz/submit-answers
{
  "quiz_id": "quiz_1716047483",
  "answers": {
    1: "B",
    2: "True",
    3: "Short answer text here",
    4: "A",
    5: "False"
  },
  "time_taken_seconds": 300
}
```

**Response:**
```json
{
  "quiz_id": "quiz_1716047483",
  "total_questions": 5,
  "correct_answers": 4,
  "score_percentage": 80.0,
  "time_taken_seconds": 300,
  "difficulty_level": "medium",
  "performance_level": "good",
  "weak_areas": ["Topic you scored low on"],
  "strong_areas": ["Topic you scored high on"],
  "timestamp": "2026-05-18T16:45:00Z"
}
```

**Performance Levels:**
```
90%+ → Excellent
80-90% → Good
70-80% → Fair
<70% → Needs Improvement
```

---

### 5. **POST /quiz/grade-answer** - Grade Single Answer
Grade one question from a stored quiz. MCQ/T-F use exact match; short answers use Gemini.

**Parameters:**
- `quiz_id` (string, required) — from generate/quick/adaptive response
- `question_id` (number, required)
- `student_answer` (string, required)
- `question_type` (`mcq` | `true_false` | `short_answer`, required)

**Example:**
```bash
POST /quiz/grade-answer
{
  "quiz_id": "quiz_1716047483",
  "question_id": 1,
  "student_answer": "B",
  "question_type": "mcq"
}
```

Quizzes are persisted in `quiz_data.db` and survive server restarts.

**Response:**
```json
{
  "status": "success",
  "question_id": 1,
  "grading": {
    "score": 0.85,
    "is_correct": true,
    "feedback": "Good answer, but missing one key point...",
    "missing_points": ["Point about mechanism"],
    "strengths": ["Correct overall understanding"],
    "suggestions": "Review the detailed process in chapter 3"
  }
}
```

---

## 🧠 Question Types Explained

### **MCQ** - Multiple Choice
- 4 options per question
- Answer: "A", "B", "C", or "D"
- Automatic grading
- Best for: Fact recall, concept understanding

### **True/False**
- Binary choice
- Answer: "True" or "False"
- Automatic grading
- Best for: Concept validation, quick checks

### **Short Answer**
- Free text response
- Answer: Any text (1-2 sentences expected)
- AI-powered grading with feedback
- Best for: Deep understanding, application

### **Mixed**
- Combination of all types (50% MCQ, 30% True/False, 20% Short Answer)
- Auto or AI grading depending on type
- Best for: Comprehensive assessment

---

## 🎓 Bloom's Taxonomy Levels

Questions are classified by cognitive level:

```
Create    - Generate new ideas (hardest)
Evaluate  - Make judgments
Analyze   - Break down concepts
Apply     - Use knowledge in new situations
Understand - Grasp meaning
Remember  - Recall facts (easiest)
```

Higher levels = harder questions

---

## 💡 Usage Examples

### Example 1: Quick Topic Quiz
```bash
# 1. Get quick 5-question quiz
GET /quiz/quick/Photosynthesis?difficulty=easy

# 2. Copy quiz_id from response
# 3. Submit answers
POST /quiz/submit-answers
{
  "quiz_id": "quiz_1716047483",
  "answers": {1: "A", 2: "True", 3: "B", 4: "False", 5: "A"},
  "time_taken_seconds": 180
}

# 4. Get results with recommendations
{
  "score_percentage": 80.0,
  "performance_level": "good",
  "weak_areas": ["Cellular structure"]
}
```

### Example 2: Adaptive Learning
```bash
# 1. Student takes several quizzes
# 2. Collect performance data
performance = [
  {"topic": "Photosynthesis", "score": 0.6},
  {"topic": "Respiration", "score": 0.9},
  {"topic": "ATP", "score": 0.5}
]

# 3. Generate adaptive quiz on weak areas
POST /quiz/adaptive
{"recent_performance": performance}

# 4. System generates quiz on "ATP" (lowest score)
# 5. Sets difficulty to "easy" (avg score 68%)
# 6. Helps student improve!
```

### Example 3: Custom Assessment
```bash
# Teacher wants specific quiz
POST /quiz/generate
{
  "topic": "Metabolism Chapter 5",
  "num_questions": 10,
  "difficulty": "hard",
  "question_type": "mcq"
}

# 30 students take the quiz
# Each submits answers
# Teacher gets class statistics

POST /quiz/submit-answers
{"quiz_id": "...", "answers": {...}}
```

---

## 📊 Performance Tips

### For Best Results:

1. **Specific Topics** - More specific topic → better questions
   - ❌ "Biology"
   - ✅ "Photosynthesis in C3 Plants"

2. **Adequate PDF Content** - Needs enough material
   - ❌ 1-page PDF
   - ✅ 10+ page chapter

3. **Difficulty Matching** - Set appropriate level
   - ❌ All "hard" questions
   - ✅ Mixed difficulty progression

4. **Question Type Selection**
   - ✅ MCQ for diagnostics
   - ✅ Short answer for application
   - ✅ Mixed for comprehensive

---

## 🔥 Common Tasks

### Generate Mid-Term Quiz
```bash
POST /quiz/generate
{
  "topic": "Chapters 1-3: Cellular Biology",
  "num_questions": 20,
  "difficulty": "medium",
  "question_type": "mixed"
}
```

### Quick Daily Quiz
```bash
GET /quiz/quick/Today's Topic?difficulty=easy
```

### Identify Struggling Student
```bash
POST /quiz/adaptive
{
  "recent_performance": [
    {"topic": "Topic1", "score": 0.4},
    {"topic": "Topic2", "score": 0.45},
    {"topic": "Topic3", "score": 0.42}
  ]
}
# System will focus on weak areas at easy difficulty
```

### Assessment Before Unit
```bash
POST /quiz/generate
{
  "topic": "Entire Unit 2",
  "num_questions": 15,
  "difficulty": "easy",
  "question_type": "mcq"
}
# Pre-assessment to gauge understanding
```

---

## 🐛 Debugging

### Quiz returns "No relevant content"
- ✅ Ensure PDF is uploaded with `POST /upload`
- ✅ Use topic name from PDF content
- ✅ Check `/stats` to see loaded documents

### Quiz generation is slow (>5 seconds)
- ✅ This is normal (Gemini API response time)
- ✅ Check internet connection
- ✅ Retry if timeout occurs

### Answers not grading correctly
- ✅ For MCQ/True-False: Ensure exact format (A/B/C/D or True/False)
- ✅ For Short Answer: AI grading is flexible, various answers ok

### Getting API errors
- ✅ Check `.env` has valid `GOOGLE_API_KEY`
- ✅ Verify internet connection
- ✅ Check server logs for detailed errors

---

## 📞 Need Help?

1. **Check Swagger UI** - http://localhost:8000/docs
2. **See Examples** - Scroll down in each endpoint doc
3. **Review Logs** - Watch server terminal for debug info
4. **Check README/INSTALLATION.md** - Detailed guides

---

**Happy Quizzing! 🎓**
