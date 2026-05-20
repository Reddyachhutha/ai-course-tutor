from pydantic import BaseModel, ConfigDict, Field
from typing import List, Dict, Any, Optional

class HealthResponse(BaseModel):
    status: str
    app_title: str
    app_version: str
    llm_model: str
    llm_provider: str
    embedding_model: str
    embedding_type: str
    vector_db: str
    total_chunks: int
    loaded_documents: List[str]
    timestamp: str
    model_config = ConfigDict(from_attributes=True)

class UploadResponse(BaseModel):
    status: str
    filename: str
    file_size_mb: float
    pages_parsed: int
    pages_with_text: int
    chunks_created: int
    chunks_stored: int
    total_time_seconds: float
    step_times: Dict[str, float]
    message: str
    upload_time: Optional[str] = None
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "status": "success",
                "filename": "course_material.pdf",
                "file_size_mb": 1.25,
                "pages_parsed": 25,
                "pages_with_text": 25,
                "chunks_created": 47,
                "chunks_stored": 47,
                "total_time_seconds": 3.45,
                "step_times": {
                    "parsing": 0.85,
                    "chunking": 0.05,
                    "embedding": 2.10,
                    "storing": 0.45
                },
                "message": "File processed successfully"
            }
        }
    )

class StatsResponse(BaseModel):
    total_chunks: int
    collection_name: str
    persist_dir: str
    status: str
    documents: List[str]
    document_count: int
    last_updated: str
    model_config = ConfigDict(from_attributes=True)

class ErrorResponse(BaseModel):
    status: str = "error"
    message: str
    detail: str = ""
    suggestion: str = ""
    model_config = ConfigDict(from_attributes=True)

class ResetResponse(BaseModel):
    status: str
    message: str
    previous_chunk_count: int
    model_config = ConfigDict(from_attributes=True)

class ChunkInfo(BaseModel):
    chunk_id: str
    source: str
    chunk_index: int
    char_count: int
    text_preview: str
    model_config = ConfigDict(from_attributes=True)

class InspectResponse(BaseModel):
    total_chunks: int
    collection_name: str
    sample_chunks: List[ChunkInfo]
    model_config = ConfigDict(from_attributes=True)


# --- Week 2 RAG Chat Schemas ---

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=1000)
    session_id: str = Field(default="student_001")
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "question": "What are the main topics covered in this course?",
                "session_id": "student_001"
            }
        }
    )

class ContextChunk(BaseModel):
    source: str
    relevance_score: float
    rank: int
    model_config = ConfigDict(from_attributes=True)

class FaithfulnessCheck(BaseModel):
    faithfulness: str
    answer_length: int
    has_disclaimer: bool
    model_config = ConfigDict(from_attributes=True)

class TimingInfo(BaseModel):
    retrieval_seconds: float
    generation_seconds: float
    memory_seconds: float
    total_seconds: float
    model_config = ConfigDict(from_attributes=True)

class ChatResponse(BaseModel):
    answer: str
    question: str
    session_id: str
    sources: List[str]
    chunks_used: int
    context_relevance: List[ContextChunk]
    faithfulness_check: FaithfulnessCheck
    model_used: str
    generation_success: bool
    timing: TimingInfo
    timestamp: str
    turn_number: int
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "answer": "Based on your uploaded course material, the main topics covered include...",
                "question": "What are the main topics covered in this course?",
                "session_id": "student_001",
                "sources": ["course_material.pdf"],
                "chunks_used": 5,
                "context_relevance": [
                    {
                        "source": "course_material.pdf",
                        "relevance_score": 0.892,
                        "rank": 1
                    }
                ],
                "faithfulness_check": {
                    "faithfulness": "faithful",
                    "answer_length": 65,
                    "has_disclaimer": False
                },
                "model_used": "gemini-3-flash-preview",
                "generation_success": True,
                "timing": {
                    "retrieval_seconds": 0.45,
                    "generation_seconds": 1.25,
                    "memory_seconds": 0.05,
                    "total_seconds": 1.75
                },
                "timestamp": "2026-05-17T16:00:00Z",
                "turn_number": 1
            }
        }
    )

class HistoryMessage(BaseModel):
    turn_number: int
    timestamp: str
    question: str
    answer: str
    sources: List[str]
    chunks_used: int
    model_config = ConfigDict(from_attributes=True)

class HistoryResponse(BaseModel):
    session_id: str
    total_turns: int
    messages: List[HistoryMessage]
    model_config = ConfigDict(from_attributes=True)

class AllSessionsResponse(BaseModel):
    total_sessions: int
    sessions: List[Dict[str, Any]]
    model_config = ConfigDict(from_attributes=True)

class ClearHistoryResponse(BaseModel):
    status: str
    session_id: str
    message: str
    model_config = ConfigDict(from_attributes=True)


# --- Quiz Generation Schemas ---

class QuizQuestion(BaseModel):
    id: int
    question: str
    type: str  # "mcq", "true_false", "short_answer"
    options: Optional[List[str]] = None  # Only for MCQ and True/False
    correct_answer: str
    explanation: str
    difficulty: str  # "easy", "medium", "hard"
    bloom_level: str  # "remember", "understand", "apply", "analyze", "evaluate", "create"
    model_config = ConfigDict(from_attributes=True)

class QuizGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=3, max_length=500, description="Topic for quiz generation")
    num_questions: int = Field(default=5, ge=1, le=10, description="Number of questions (1-10)")
    difficulty: str = Field(default="medium", description="easy, medium, or hard")
    question_type: str = Field(default="mcq", description="mcq, true_false, short_answer, or mixed")
    source: Optional[str] = Field(default=None, description="Source PDF filename to use for quiz generation. If omitted, uses the most recently uploaded PDF.")
    recent_hours: int = Field(default=24, ge=1, description="Number of hours to consider a PDF recent when source is not provided.")
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "topic": "Photosynthesis in Plants",
                "num_questions": 5,
                "difficulty": "medium",
                "question_type": "mcq",
                "source": None,
                "recent_hours": 24
            }
        }
    )

class QuizTimingInfo(BaseModel):
    retrieval_seconds: float
    generation_seconds: float
    total_seconds: float
    model_config = ConfigDict(from_attributes=True)

class QuizResponse(BaseModel):
    status: str
    quiz_id: str
    topic: str
    difficulty: str
    question_type: str
    num_questions: int
    questions: List[QuizQuestion]
    sources: List[str]
    instructions: str
    timing: QuizTimingInfo
    timestamp: str
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "status": "success",
                "quiz_id": "quiz_1716047483",
                "topic": "Photosynthesis",
                "difficulty": "medium",
                "question_type": "mcq",
                "num_questions": 5,
                "questions": [
                    {
                        "id": 1,
                        "question": "What is the primary purpose of photosynthesis?",
                        "type": "mcq",
                        "options": ["A) To produce oxygen", "B) To convert light energy into chemical energy", "C) To absorb CO2", "D) All of the above"],
                        "correct_answer": "B",
                        "explanation": "Photosynthesis converts light energy into chemical energy stored in glucose.",
                        "difficulty": "medium",
                        "bloom_level": "understand"
                    }
                ],
                "sources": ["course_material.pdf"],
                "instructions": "Select the correct option (A, B, C, or D) for each question.",
                "timing": {
                    "retrieval_seconds": 0.45,
                    "generation_seconds": 2.15,
                    "total_seconds": 2.60
                },
                "timestamp": "2026-05-18T16:30:00Z"
            }
        }
    )

class GradeAnswerRequest(BaseModel):
    quiz_id: str = Field(..., description="Quiz ID from quiz generation")
    question_id: int = Field(..., description="ID of the question")
    student_answer: str = Field(..., min_length=1, max_length=1000, description="Student's answer")
    question_type: str = Field(..., description="mcq, true_false, or short_answer")
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "quiz_id": "quiz_1716047483",
                "question_id": 1,
                "student_answer": "B",
                "question_type": "mcq"
            }
        }
    )

class GradingResult(BaseModel):
    score: float  # 0.0 to 1.0
    is_correct: bool
    feedback: str
    missing_points: Optional[List[str]] = None
    strengths: Optional[List[str]] = None
    suggestions: str
    model_config = ConfigDict(from_attributes=True)

class AnswerGradingResponse(BaseModel):
    status: str
    question_id: int
    grading: GradingResult
    model_config = ConfigDict(from_attributes=True)

class QuizSubmissionRequest(BaseModel):
    quiz_id: str = Field(..., description="Quiz ID")
    answers: Dict[int, str] = Field(..., description="Map of question_id to answer")
    time_taken_seconds: Optional[int] = None
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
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
        }
    )

class QuizResultsSummary(BaseModel):
    quiz_id: str
    total_questions: int
    correct_answers: int
    score_percentage: float
    time_taken_seconds: Optional[int]
    difficulty_level: str
    performance_level: str  # "excellent", "good", "fair", "needs_improvement"
    weak_areas: List[str]
    strong_areas: List[str]
    timestamp: str
    correct_questions: Optional[List[str]] = None  # Questions student got right
    incorrect_details: Optional[List[Dict[str, Any]]] = None  # Wrong questions with correct answers
    model_config = ConfigDict(from_attributes=True)

class AdaptiveQuizRequest(BaseModel):
    recent_performance: List[Dict[str, Any]] = Field(..., description="List of recent quiz performance data")
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "recent_performance": [
                    {"topic": "Photosynthesis", "score": 0.6, "timestamp": "2026-05-18T10:00:00Z"},
                    {"topic": "Respiration", "score": 0.8, "timestamp": "2026-05-18T11:00:00Z"},
                    {"topic": "Photosynthesis", "score": 0.65, "timestamp": "2026-05-18T12:00:00Z"}
                ]
            }
        }
    )
