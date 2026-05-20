import time
import logging
import json
import re
from typing import List, Dict, Any, Optional
from datetime import datetime

from google.genai import types
from google.genai.errors import ClientError

from backend.config import settings
from backend.gemini_client import get_gemini_client
from backend.chat.retriever import Retriever
from backend.database.vector_store import VectorStore

logger = logging.getLogger(__name__)


class QuizGenerator:
    """Creates educational quizzes from course material using RAG + Gemini."""

    def __init__(self):
        try:
            self.client = get_gemini_client()
            self.model_name = settings.LLM_MODEL
            self.retriever = Retriever()
            self.vector_store = VectorStore()
            print("QuizGenerator ready: Gemini Quiz Generation initialized")
        except Exception as e:
            logger.error(f"Failed to initialize QuizGenerator: {str(e)}")
            raise RuntimeError("Failed to initialize QuizGenerator") from e

    def _choose_source(self, source: Optional[str], recent_hours: int) -> Optional[str]:
        all_sources = self.vector_store.list_sources()
        if source:
            if source in all_sources:
                return source
            raise ValueError(f"Source '{source}' was not found in uploaded course material.")

        recent_sources = self.vector_store.get_recent_sources(hours=recent_hours)
        if recent_sources:
            return recent_sources[0]

        sources_with_meta = self.vector_store.get_sources_with_metadata()
        if sources_with_meta:
            return sources_with_meta[0].get("source")

        return None

    def generate_quiz(
        self,
        topic: str,
        num_questions: int = 5,
        difficulty: str = "medium",
        question_type: str = "mcq",
        source: Optional[str] = None,
        recent_hours: int = 24
    ) -> Dict[str, Any]:
        start_time = time.time()

        if num_questions < 1 or num_questions > 10:
            num_questions = 5
        if difficulty not in ["easy", "medium", "hard"]:
            difficulty = "medium"
        if question_type not in ["mcq", "true_false", "short_answer", "mixed"]:
            question_type = "mcq"

        try:
            selected_source = self._choose_source(source, recent_hours)
            if selected_source:
                logger.info(f"Using source '{selected_source}' for quiz generation")
            else:
                logger.info("No valid source found; quiz will use all uploaded course material")

            t_start = time.time()
            logger.info(f"Retrieving context for topic: {topic} source={selected_source}")
            chunks = self.retriever.retrieve(topic, top_k=5, source_filter=selected_source)
            retrieval_time = round(time.time() - t_start, 3)

            if not chunks:
                return {
                    "status": "error",
                    "message": "No relevant content found in the selected course material for this topic",
                    "topic": topic
                }

            formatted_context = self.retriever.format_context(chunks)

            t_start = time.time()
            questions = self._generate_questions(
                topic=topic,
                context=formatted_context,
                num_questions=num_questions,
                difficulty=difficulty,
                question_type=question_type
            )
            generation_time = round(time.time() - t_start, 3)

            if not questions:
                return {
                    "status": "error",
                    "message": "Failed to generate quiz questions",
                    "topic": topic
                }

            total_time = round(time.time() - start_time, 3)
            sources = self.retriever.get_unique_sources(chunks)
            if selected_source and selected_source not in sources:
                sources.insert(0, selected_source)

            return {
                "status": "success",
                "quiz_id": f"quiz_{int(time.time())}",
                "topic": topic,
                "difficulty": difficulty,
                "question_type": question_type,
                "num_questions": len(questions),
                "questions": questions,
                "sources": sources,
                "timing": {
                    "retrieval_seconds": retrieval_time,
                    "generation_seconds": generation_time,
                    "total_seconds": total_time
                },
                "timestamp": datetime.now().isoformat(),
                "instructions": self._get_quiz_instructions(question_type)
            }

        except Exception as e:
            logger.error(f"Error generating quiz: {str(e)}")
            return {
                "status": "error",
                "message": f"Error generating quiz: {str(e)}",
                "topic": topic
            }

    def _generate_questions(
        self,
        topic: str,
        context: str,
        num_questions: int,
        difficulty: str,
        question_type: str
    ) -> List[Dict[str, Any]]:
        difficulty_hints = {
            "easy": "These questions should test basic understanding and recall of facts.",
            "medium": "These questions should test understanding, application, and comprehension.",
            "hard": "These questions should test deep analysis, critical thinking, and synthesis."
        }

        type_instructions = {
            "mcq": "Generate multiple-choice questions with 4 options each. Format as JSON.",
            "true_false": "Generate true/false questions. Format as JSON.",
            "short_answer": "Generate short-answer questions (1-2 sentence expected). Format as JSON.",
            "mixed": "Generate a mix of MCQ (50%), True/False (30%), and Short Answer (20%). Format as JSON."
        }

        prompt = f"""
You are an expert educational content creator. Generate educational quiz questions based on the provided course material.

TOPIC: {topic}
DIFFICULTY LEVEL: {difficulty.upper()}
QUESTION TYPE: {question_type.upper()}
NUMBER OF QUESTIONS: {num_questions}

INSTRUCTIONS:
- {difficulty_hints.get(difficulty, difficulty_hints['medium'])}
- {type_instructions.get(question_type, type_instructions['mcq'])}
- Questions MUST be based ONLY on the provided context
- Each question should test a different concept or subtopic
- Avoid repetitive questions
- Make questions clear and unambiguous

COURSE MATERIAL CONTEXT:
========================
{context}
========================

RESPONSE FORMAT (VALID JSON ONLY):
{{
  "questions": [
    {{
      "id": 1,
      "question": "Question text here?",
      "type": "{question_type if question_type != 'mixed' else 'mcq'}",
      "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
      "correct_answer": "A",
      "explanation": "Why this is correct based on the course material",
      "difficulty": "{difficulty}",
      "bloom_level": "remember|understand|apply|analyze|evaluate|create"
    }}
  ]
}}

Generate NOW. Return ONLY valid JSON, no markdown, no explanation:
"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            response_text = (response.text or "").strip()

            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()

            quiz_data = json.loads(response_text)
            return quiz_data.get("questions", [])

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {str(e)}")
            return []
        except ClientError as e:
            logger.error(f"Error calling Gemini API for questions: {str(e)}")
            return []
        except Exception as e:
            logger.error(f"Error calling Gemini API for questions: {str(e)}")
            return []

    def grade_student_answer(
        self,
        question: str,
        student_answer: str,
        correct_answer: str,
        question_type: str,
        context: str
    ) -> Dict[str, Any]:
        prompt = f"""
You are an expert educator. Evaluate this student's answer to a quiz question.

QUESTION: {question}
QUESTION TYPE: {question_type}

STUDENT'S ANSWER: {student_answer}
EXPECTED ANSWER: {correct_answer}

COURSE CONTEXT:
{context}

Evaluate the student's answer on:
1. Accuracy - Does it match the course material?
2. Completeness - Does it cover key points?
3. Clarity - Is it well explained?

Respond in JSON format:
{{
  "score": 0.0,
  "is_correct": true,
  "feedback": "Specific feedback on what they got right/wrong",
  "missing_points": ["Point 1"],
  "strengths": ["Strength 1"],
  "suggestions": "How to improve"
}}

Respond with ONLY valid JSON:
"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            response_text = (response.text or "").strip()

            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()

            grading = json.loads(response_text)
            return {"status": "success", **grading}
        except Exception as e:
            logger.error(f"Error grading answer: {str(e)}")
            return {"status": "error", "message": str(e)}

    def _get_quiz_instructions(self, question_type: str) -> str:
        instructions = {
            "mcq": "Select the correct option (A, B, C, or D) for each question.",
            "true_false": "Answer True or False for each statement.",
            "short_answer": "Write a brief 1-2 sentence answer for each question.",
            "mixed": "Answer multiple choice, true/false, and short answer questions."
        }
        return instructions.get(question_type, instructions["mcq"])

    def generate_quiz_from_topic(self, topic: str, difficulty: str = "medium") -> Dict[str, Any]:
        return self.generate_quiz(
            topic=topic,
            num_questions=5,
            difficulty=difficulty,
            question_type="mcq"
        )

    def adaptive_quiz(self, recent_performance: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not recent_performance:
            return {"status": "error", "message": "No performance data available"}

        avg_score = sum(p.get("score", 0) for p in recent_performance) / len(recent_performance)
        weak_topics = [p["topic"] for p in recent_performance if p.get("score", 0) < 0.7]

        if avg_score < 0.5:
            difficulty = "easy"
        elif avg_score < 0.75:
            difficulty = "medium"
        else:
            difficulty = "hard"

        topic = weak_topics[0] if weak_topics else recent_performance[0].get("topic", "General")

        logger.info(f"Generating adaptive quiz for weak topic: {topic} at {difficulty} level")

        return self.generate_quiz(
            topic=topic,
            num_questions=5,
            difficulty=difficulty,
            question_type="mcq"
        )
