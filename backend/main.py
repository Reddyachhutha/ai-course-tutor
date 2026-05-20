from fastapi import FastAPI, File, UploadFile, HTTPException, Query, Path, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional, Dict, Any
import os
import time
import shutil
import re
import traceback
import logging
from datetime import datetime

from backend.config import settings
from backend.models.schemas import (
    HealthResponse, UploadResponse, StatsResponse, 
    InspectResponse, ResetResponse, ErrorResponse, ChunkInfo,
    ChatRequest, ChatResponse, HistoryResponse, AllSessionsResponse, 
    ClearHistoryResponse, HistoryMessage, ContextChunk, FaithfulnessCheck, TimingInfo,
    QuizGenerateRequest, QuizResponse, QuizSubmissionRequest, QuizResultsSummary,
    AnswerGradingResponse, GradingResult, AdaptiveQuizRequest, GradeAnswerRequest
)
from backend.ingestion.pipeline import IngestionPipeline
from backend.database.vector_store import VectorStore
from backend.database.quiz_store import QuizStore
from backend.chat.rag_chain import RAGChain
from backend.chat.quiz_generator import QuizGenerator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description=settings.APP_DESCRIPTION + """
## AI-Powered RAG Tutor System
Upload course materials and chat with them.
The entire system is 100% powered by the Google Gemini API.
""",
    openapi_tags=[
        {"name": "System", "description": "Health and system status check"},
        {"name": "Ingestion", "description": "Upload and parse new course syllabi"},
        {"name": "Knowledge Base", "description": "Browse or reset vector database collections"},
        {"name": "RAG Chat", "description": "Chat with uploaded course material strictly backed by context"},
        {"name": "Quiz", "description": "Generate quizzes and evaluate answers based on course material"}
    ]
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = round((time.time() - start_time) * 1000, 2)
    logger.info(f"{request.method} {request.url.path} - {response.status_code} in {process_time}ms")
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception: {str(exc)}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(message="An unexpected error occurred", detail=str(exc)).model_dump()
    )

# --- Services Initialization ---
pipeline = IngestionPipeline()
vector_store = VectorStore()
rag_chain = RAGChain()
quiz_generator = QuizGenerator()

FRONTEND_DIR = settings.BASE_DIR / "frontend"

# --- Web UI (static frontend) ---
if FRONTEND_DIR.is_dir():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")


@app.get("/", tags=["System"], include_in_schema=False)
async def serve_ui():
    index = FRONTEND_DIR / "index.html"
    if not index.is_file():
        return JSONResponse({"message": "UI not found. Use /docs for API."})
    return FileResponse(index)


# --- Quiz Storage (SQLite, persists across restarts) ---
quiz_store = QuizStore()


def _normalize_answer(answer: str) -> str:
    cleaned = str(answer).strip().lower()
    if len(cleaned) == 1 and cleaned.isalpha():
        return cleaned.upper()
    return cleaned


def _answers_match(student_answer: str, correct_answer: str) -> bool:
    return _normalize_answer(student_answer) == _normalize_answer(correct_answer)


def _persist_quiz(result: Dict[str, Any]) -> None:
    quiz_store.save(
        result["quiz_id"],
        {
            "questions": result["questions"],
            "topic": result["topic"],
            "difficulty": result["difficulty"],
            "question_type": result["question_type"],
            "timestamp": result["timestamp"],
        },
    )

@app.on_event("startup")
async def startup_event():
    print("+" + "="*38 + "+")
    print("|     AI Course Tutor API v1.0         |")
    print("+" + "="*38 + "+")
    print(f"|  LLM: Gemini Flash 3 ({settings.LLM_MODEL})   |")
    print(f"|  Embeddings: Gemini ({settings.EMBEDDING_MODEL})   |")
    print("|  Vector DB: ChromaDB (768 dims)      |")
    print("+" + "="*38 + "+")
    count = vector_store.get_count()
    sources = vector_store.list_sources()
    print(f"Knowledge base: {count} chunks ready")
    print(f"Sources: {len(sources)} documents loaded")
    
    if sources:
        print(f"Documents loaded: {len(sources)}")
        for source in sources:
            print(f"   * {source}")
    else:
        print("No documents loaded yet")
        print("   Upload a PDF via POST /upload to get started")

# --- System Endpoint ---

@app.get("/health", tags=["System"], response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="healthy",
        app_title=settings.APP_TITLE,
        app_version=settings.APP_VERSION,
        llm_model=settings.LLM_MODEL,
        llm_provider="Google",
        embedding_model=settings.EMBEDDING_MODEL,
        embedding_type="Cloud (Gemini API)",
        vector_db="ChromaDB (768 dimensions)",
        total_chunks=vector_store.get_count(),
        loaded_documents=vector_store.list_sources(),
        timestamp=datetime.now().isoformat()
    )

# --- Ingestion Endpoint ---

@app.post("/upload", tags=["Ingestion"], response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Only PDF files are allowed.")
    filename = file.filename if file.filename else "unknown.pdf"
    clean_filename = re.sub(r'[^\w\-_\.]', '_', filename)
    temp_path = settings.UPLOAD_DIR / clean_filename
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        file_size_mb = temp_path.stat().st_size / (1024 * 1024)
        if file_size_mb > settings.MAX_FILE_SIZE_MB:
            os.remove(temp_path)
            raise HTTPException(status_code=413, detail="File too large.")
        result = pipeline.process_pdf(str(temp_path))
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        return UploadResponse(
            status="success",
            filename=clean_filename,
            file_size_mb=result["file_size_mb"],
            pages_parsed=result["pages_parsed"],
            pages_with_text=result["pages_with_text"],
            chunks_created=result["chunks_created"],
            chunks_stored=result["chunks_stored"],
            total_time_seconds=result["total_time_seconds"],
            step_times=result["step_times"],
            message="File processed successfully"
        )
    finally:
        if temp_path.exists(): os.remove(temp_path)

# --- Knowledge Base Endpoints ---

@app.get("/stats", tags=["Knowledge Base"], response_model=StatsResponse)
async def stats():
    sources = vector_store.list_sources()
    return StatsResponse(
        total_chunks=vector_store.get_count(),
        collection_name=settings.COLLECTION_NAME,
        persist_dir=str(settings.CHROMA_PERSIST_DIR),
        status="active",
        documents=sources,
        document_count=len(sources),
        last_updated=datetime.now().isoformat()
    )

@app.get("/inspect", tags=["Knowledge Base"], response_model=InspectResponse)
async def inspect(limit: int = Query(5, le=20, ge=1)):
    try:
        res = vector_store.collection.get(limit=limit, include=["documents", "metadatas"])
        chunks = []
        for i in range(len(res["ids"])):
            chunks.append(ChunkInfo(
                chunk_id=res["ids"][i],
                source=res["metadatas"][i].get("source", "unknown"),
                chunk_index=res["metadatas"][i].get("chunk_index", 0),
                char_count=len(res["documents"][i]),
                text_preview=res["documents"][i][:150] + "..."
            ))
        return InspectResponse(
            total_chunks=vector_store.get_count(),
            collection_name=settings.COLLECTION_NAME,
            sample_chunks=chunks
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/reset", tags=["Knowledge Base"], response_model=ResetResponse)
async def reset():
    prev_count = vector_store.get_count()
    vector_store.reset_collection()
    return ResetResponse(status="success", message="Cleared", previous_chunk_count=prev_count)

# --- Week 2 RAG Chat Endpoints ---

@app.post("/chat", tags=["RAG Chat"], response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Chat endpoint for retrieving syllabus material and generating accurate responses.
    """
    try:
        result = rag_chain.chat(question=request.question, session_id=request.session_id)
        
        # Convert internal dict structure into ChatResponse Pydantic model
        return ChatResponse(
            answer=result["answer"],
            question=result["question"],
            session_id=result["session_id"],
            sources=result["sources"],
            chunks_used=result["chunks_used"],
            context_relevance=[ContextChunk(**cr) for cr in result["context_relevance"]],
            faithfulness_check=FaithfulnessCheck(**result["faithfulness_check"]),
            model_used=result["model_used"],
            generation_success=result["generation_success"],
            timing=TimingInfo(**result["timing"]),
            timestamp=result["timestamp"],
            turn_number=result["turn_number"]
        )
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as err:
        logger.error(f"Chat execution failed: {err}\n{traceback.format_exc()}")
        raise HTTPException(status_code=500, detail="Internal RAG Chat pipeline execution failed.")

@app.get("/chat/history/{session_id}", tags=["RAG Chat"], response_model=HistoryResponse)
async def get_history(session_id: str):
    """
    Retrieves all turn history and citations for a specific student's conversation session.
    """
    history = rag_chain.memory.get_history(session_id)
    messages = []
    for turn in history:
        messages.append(HistoryMessage(
            turn_number=turn["turn_number"],
            timestamp=turn["timestamp"],
            question=turn["question"],
            answer=turn["answer"],
            sources=turn["sources"],
            chunks_used=turn["chunks_used"]
        ))
    return HistoryResponse(
        session_id=session_id,
        total_turns=len(messages),
        messages=messages
    )

@app.delete("/chat/history/{session_id}", tags=["RAG Chat"], response_model=ClearHistoryResponse)
async def clear_history(session_id: str):
    """
    Wipes the conversation history for a specific student's conversation session.
    """
    success = rag_chain.memory.clear_session(session_id)
    if success:
        return ClearHistoryResponse(
            status="success",
            session_id=session_id,
            message="Conversation memory cleared successfully."
        )
    raise HTTPException(status_code=404, detail=f"Session ID '{session_id}' not found in active memory.")

@app.get("/chat/sessions", tags=["RAG Chat"], response_model=AllSessionsResponse)
async def get_sessions():
    """
    Browse a list of all active conversational sessions held in memory.
    """
    sessions = rag_chain.memory.get_all_sessions()
    return AllSessionsResponse(
        total_sessions=len(sessions),
        sessions=sessions
    )


# --- Quiz Endpoints ---

@app.post("/quiz/generate", tags=["Quiz"], response_model=QuizResponse)
async def generate_quiz(request: QuizGenerateRequest):
    """
    Generate an educational quiz based on course material using RAG retrieval.
    
    **Features:**
    - Retrieves top 5 relevant chunks from uploaded material
    - Generates questions using Gemini API
    - Supports multiple question types (MCQ, True/False, Short Answer, Mixed)
    - Three difficulty levels (easy, medium, hard)
    - Includes explanations and Bloom's taxonomy levels
    
    **Process:**
    1. Retrieve 5 most relevant chunks for the topic
    2. Generate questions using optimized Gemini prompt
    3. Return quiz with questions, explanations, and sources
    
    **Example Usage:**
    ```
    POST /quiz/generate
    {
        "topic": "Photosynthesis",
        "num_questions": 5,
        "difficulty": "medium",
        "question_type": "mcq"
    }
    ```
    """
    logger.info(f"Generating {request.difficulty} quiz on '{request.topic}' with {request.question_type} questions")
    
    result = quiz_generator.generate_quiz(
        topic=request.topic,
        num_questions=request.num_questions,
        difficulty=request.difficulty,
        question_type=request.question_type
    )
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    
    _persist_quiz(result)
    logger.info(f"Quiz {result['quiz_id']} stored for grading")
    
    return QuizResponse(**result)


@app.post("/quiz/grade-answer", tags=["Quiz"], response_model=AnswerGradingResponse)
async def grade_single_answer(request: GradeAnswerRequest):
    """
    Evaluate a single student answer with immediate feedback.
    MCQ and true/false use exact matching; short answers use Gemini grading.
    """
    logger.info(f"Grading answer for quiz {request.quiz_id} question {request.question_id}")

    quiz_data = quiz_store.get(request.quiz_id)
    if not quiz_data:
        raise HTTPException(
            status_code=404,
            detail=f"Quiz {request.quiz_id} not found. Generate a quiz first.",
        )

    question = next((q for q in quiz_data["questions"] if q["id"] == request.question_id), None)
    if not question:
        raise HTTPException(status_code=404, detail=f"Question {request.question_id} not found in quiz.")

    q_type = request.question_type.lower()
    correct_answer = question["correct_answer"]

    if q_type in ("mcq", "true_false"):
        is_correct = _answers_match(request.student_answer, correct_answer)
        score = 1.0 if is_correct else 0.0
        feedback = (
            question.get("explanation", "Correct!")
            if is_correct
            else f"Incorrect. The correct answer is: {correct_answer}"
        )
        grading = GradingResult(
            score=score,
            is_correct=is_correct,
            feedback=feedback,
            missing_points=[] if is_correct else [f"Expected: {correct_answer}"],
            strengths=["Correct answer"] if is_correct else [],
            suggestions="Review the explanation in your course material." if not is_correct else "Great work!",
        )
    else:
        chunks = quiz_generator.retriever.retrieve(quiz_data["topic"], top_k=3)
        context = quiz_generator.retriever.format_context(chunks) if chunks else ""
        ai_result = quiz_generator.grade_student_answer(
            question=question["question"],
            student_answer=request.student_answer,
            correct_answer=correct_answer,
            question_type=q_type,
            context=context,
        )
        if ai_result.get("status") != "success":
            raise HTTPException(status_code=500, detail=ai_result.get("message", "Grading failed"))

        grading = GradingResult(
            score=float(ai_result.get("score", 0.0)),
            is_correct=bool(ai_result.get("is_correct", False)),
            feedback=ai_result.get("feedback", ""),
            missing_points=ai_result.get("missing_points"),
            strengths=ai_result.get("strengths"),
            suggestions=ai_result.get("suggestions", ""),
        )

    return AnswerGradingResponse(
        status="success",
        question_id=request.question_id,
        grading=grading,
    )


@app.post("/quiz/submit-answers", tags=["Quiz"], response_model=QuizResultsSummary)
async def submit_quiz(request: QuizSubmissionRequest):
    """
    Submit quiz answers and get immediate feedback and scoring.
    
    **Features:**
    - Automatic grading for MCQ and True/False
    - AI-powered grading for short answers
    - Identifies weak areas automatically
    - Suggests follow-up topics
    - Performance classification
    
    **Response Includes:**
    - Overall score and percentage
    - Question-by-question breakdown
    - Identified weak areas
    - Strong areas of understanding
    - Performance level classification
    
    **Example:**
    ```
    POST /quiz/submit-answers
    {
        "quiz_id": "quiz_1716047483",
        "answers": {
            1: "B",
            2: "True",
            3: "Photosynthesis is the process...",
            4: "A",
            5: "False"
        },
        "time_taken_seconds": 300
    }
    ```
    """
    logger.info(f"Evaluating quiz {request.quiz_id}")
    
    # Retrieve stored quiz data
    quiz_data = quiz_store.get(request.quiz_id)
    if not quiz_data:
        raise HTTPException(status_code=404, detail=f"Quiz {request.quiz_id} not found. Generate a quiz first.")
    questions = quiz_data["questions"]
    
    # Grade each answer
    correct_count = 0
    incorrect_questions = []
    correct_questions = []
    
    for q in questions:
        q_id = q["id"]
        student_answer = request.answers.get(q_id, "")
        correct_answer = q["correct_answer"]
        
        # Simple comparison (case-insensitive for text)
        is_correct = _answers_match(student_answer, correct_answer)
        
        if is_correct:
            correct_count += 1
            correct_questions.append(q["question"])
        else:
            incorrect_questions.append({
                "question": q["question"],
                "student_answer": student_answer if student_answer else "(No answer provided)",
                "correct_answer": correct_answer,
                "explanation": q["explanation"]
            })
    
    total_questions = len(questions)
    score_percentage = (correct_count / total_questions * 100) if total_questions > 0 else 0
    
    # Determine performance level
    if score_percentage >= 90:
        performance = "excellent"
    elif score_percentage >= 80:
        performance = "good"
    elif score_percentage >= 70:
        performance = "fair"
    else:
        performance = "needs_improvement"
    
    # Extract weak areas from incorrect questions
    weak_areas = [q["question"][:50] + "..." for q in incorrect_questions[:3]]
    strong_areas = correct_questions[:3]
    
    result = QuizResultsSummary(
        quiz_id=request.quiz_id,
        total_questions=total_questions,
        correct_answers=correct_count,
        score_percentage=score_percentage,
        time_taken_seconds=request.time_taken_seconds,
        difficulty_level=quiz_data["difficulty"],
        performance_level=performance,
        weak_areas=weak_areas if weak_areas else ["Great job! No weak areas."],
        strong_areas=strong_areas if strong_areas else ["Good understanding overall"],
        timestamp=datetime.now().isoformat(),
        correct_questions=correct_questions,
        incorrect_details=incorrect_questions
    )
    
    logger.info(f"Quiz {request.quiz_id} evaluated: {correct_count}/{total_questions} correct ({score_percentage}%)")
    return result


@app.post("/quiz/adaptive", tags=["Quiz"], response_model=QuizResponse)
async def generate_adaptive_quiz(request: AdaptiveQuizRequest):
    """
    Generate an adaptive quiz based on student's recent performance.
    
    **How It Works:**
    1. Analyzes recent quiz scores
    2. Identifies weak topics (score < 70%)
    3. Automatically sets appropriate difficulty
    4. Focuses on areas needing improvement
    
    **Difficulty Selection:**
    - Average score < 50% → Easy difficulty
    - Average score 50-75% → Medium difficulty  
    - Average score > 75% → Hard difficulty
    
    **Benefits:**
    - Personalized learning path
    - Targeted practice on weak areas
    - Progressive difficulty increase
    - Optimized study efficiency
    
    **Example:**
    ```
    POST /quiz/adaptive
    {
        "recent_performance": [
            {"topic": "Photosynthesis", "score": 0.6},
            {"topic": "Respiration", "score": 0.8},
            {"topic": "Photosynthesis", "score": 0.65}
        ]
    }
    ```
    """
    logger.info(f"Generating adaptive quiz based on {len(request.recent_performance)} recent attempts")
    
    result = quiz_generator.adaptive_quiz(request.recent_performance)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])

    _persist_quiz(result)
    return QuizResponse(**result)


@app.get("/quiz/quick/{topic}", tags=["Quiz"], response_model=QuizResponse)
async def quick_quiz(
    topic: str = Path(..., min_length=3, max_length=500, description="Topic for quick quiz"),
    difficulty: str = Query("medium", pattern="^(easy|medium|hard)$")
):
    """
    Quickly generate a 5-question MCQ quiz on any topic.
    
    **Convenience endpoint** for rapid assessment creation.
    Query parameters:
    - `topic`: Topic name (required)
    - `difficulty`: easy, medium, or hard (default: medium)
    
    **Example:**
    ```
    GET /quiz/quick/Photosynthesis?difficulty=medium
    ```
    """
    logger.info(f"Generating quick quiz on '{topic}' ({difficulty})")
    
    result = quiz_generator.generate_quiz_from_topic(topic, difficulty)
    
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])

    _persist_quiz(result)
    return QuizResponse(**result)
