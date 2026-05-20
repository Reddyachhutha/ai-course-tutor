import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.append(str(Path(__file__).parent.parent))

from backend.main import app

client = TestClient(app)

class QuizEndpointTestCase(unittest.TestCase):
    def test_generate_quiz_success(self):
        payload = {
            "topic": "Photosynthesis",
            "num_questions": 1,
            "difficulty": "medium",
            "question_type": "mcq"
        }

        expected_response = {
            "status": "success",
            "quiz_id": "quiz_123",
            "topic": payload["topic"],
            "difficulty": payload["difficulty"],
            "question_type": payload["question_type"],
            "num_questions": 1,
            "questions": [
                {
                    "id": 1,
                    "question": "What is photosynthesis?",
                    "type": "mcq",
                    "options": ["A) A process that converts light into energy", "B) A process that destroys plants", "C) A method for animal digestion", "D) A type of chemical reaction"],
                    "correct_answer": "A",
                    "explanation": "Photosynthesis converts light energy into chemical energy in plants.",
                    "difficulty": "medium",
                    "bloom_level": "understand"
                }
            ],
            "sources": ["course_material.pdf"],
            "instructions": "Select the correct option (A, B, C, or D) for each question.",
            "timing": {
                "retrieval_seconds": 0.5,
                "generation_seconds": 1.5,
                "total_seconds": 2.0
            },
            "timestamp": "2026-05-20T12:00:00Z"
        }

        with patch("backend.main.quiz_generator.generate_quiz", return_value=expected_response):
            response = client.post("/quiz/generate", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["topic"], payload["topic"])
        self.assertEqual(data["num_questions"], 1)
        self.assertEqual(len(data["questions"]), 1)
        self.assertEqual(data["questions"][0]["type"], "mcq")

    def test_generate_quiz_error(self):
        payload = {
            "topic": "Unknown topic",
            "num_questions": 5,
            "difficulty": "easy",
            "question_type": "mcq"
        }

        error_response = {
            "status": "error",
            "message": "No relevant content found for the requested topic"
        }

        with patch("backend.main.quiz_generator.generate_quiz", return_value=error_response):
            response = client.post("/quiz/generate", json=payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], error_response["message"])

    def test_quick_quiz_success(self):
        expected_response = {
            "status": "success",
            "quiz_id": "quiz_456",
            "topic": "Cellular Respiration",
            "difficulty": "medium",
            "question_type": "mcq",
            "num_questions": 5,
            "questions": [
                {
                    "id": 1,
                    "question": "What is the main product of cellular respiration?",
                    "type": "mcq",
                    "options": ["A) Oxygen", "B) ATP", "C) Glucose", "D) Carbon dioxide"],
                    "correct_answer": "B",
                    "explanation": "ATP is the energy product of cellular respiration.",
                    "difficulty": "medium",
                    "bloom_level": "understand"
                }
            ],
            "sources": ["course_material.pdf"],
            "instructions": "Select the correct option (A, B, C, or D) for each question.",
            "timing": {
                "retrieval_seconds": 0.4,
                "generation_seconds": 1.2,
                "total_seconds": 1.6
            },
            "timestamp": "2026-05-20T12:01:00Z"
        }

        with patch("backend.main.quiz_generator.generate_quiz_from_topic", return_value=expected_response):
            response = client.get("/quiz/quick/Cellular%20Respiration?difficulty=medium")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["difficulty"], "medium")
        self.assertGreaterEqual(len(data["questions"]), 1)

    def test_adaptive_quiz_success(self):
        expected_response = {
            "status": "success",
            "quiz_id": "quiz_789",
            "topic": "Photosynthesis",
            "difficulty": "easy",
            "question_type": "mcq",
            "num_questions": 5,
            "questions": [
                {
                    "id": 1,
                    "question": "What is the first step of photosynthesis?",
                    "type": "mcq",
                    "options": ["A) Light absorption", "B) Carbon fixation", "C) Water uptake", "D) Sugar transport"],
                    "correct_answer": "A",
                    "explanation": "Light absorption begins the photosynthesis process.",
                    "difficulty": "easy",
                    "bloom_level": "remember"
                }
            ],
            "sources": ["course_material.pdf"],
            "instructions": "Select the correct option (A, B, C, or D) for each question.",
            "timing": {
                "retrieval_seconds": 0.6,
                "generation_seconds": 1.7,
                "total_seconds": 2.3
            },
            "timestamp": "2026-05-20T12:02:00Z"
        }

        payload = {
            "recent_performance": [
                {"topic": "Photosynthesis", "score": 0.5},
                {"topic": "Cell Structure", "score": 0.65}
            ]
        }

        with patch("backend.main.quiz_generator.adaptive_quiz", return_value=expected_response):
            response = client.post("/quiz/adaptive", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["difficulty"], "easy")

    def test_submit_quiz_answers(self):
        payload = {
            "quiz_id": "quiz_321",
            "answers": {
                "1": "A",
                "2": "B",
                "3": "C"
            },
            "time_taken_seconds": 120
        }
        
        from backend.main import quiz_store
        quiz_store["quiz_321"] = {
            "questions": [
                {"id": 1, "question": "Q1", "correct_answer": "A", "explanation": "Because...", "difficulty": "easy", "bloom_level": "remember"},
                {"id": 2, "question": "Q2", "correct_answer": "B", "explanation": "Because...", "difficulty": "easy", "bloom_level": "remember"},
                {"id": 3, "question": "Q3", "correct_answer": "D", "explanation": "Because...", "difficulty": "easy", "bloom_level": "remember"}
            ],
            "topic": "Test",
            "difficulty": "easy",
            "question_type": "mcq",
            "timestamp": "2026-05-20T12:00:00Z"
        }

        response = client.post("/quiz/submit-answers", json=payload)
        self.assertEqual(response.status_code, 200)

        data = response.json()
        self.assertEqual(data["quiz_id"], payload["quiz_id"])
        self.assertEqual(data["total_questions"], 3)
        self.assertEqual(data["correct_answers"], 2)  # Questions 1 and 2 are correct
        self.assertEqual(data["time_taken_seconds"], 120)
        self.assertIn("performance_level", data)
        self.assertIn("incorrect_details", data)

    def test_grade_single_answer_mcq(self):
        from backend.main import quiz_store

        quiz_store["quiz_grade"] = {
            "questions": [
                {
                    "id": 1,
                    "question": "What is photosynthesis?",
                    "correct_answer": "B",
                    "explanation": "Photosynthesis converts light to chemical energy.",
                    "difficulty": "medium",
                    "bloom_level": "understand",
                }
            ],
            "topic": "Photosynthesis",
            "difficulty": "medium",
            "question_type": "mcq",
            "timestamp": "2026-05-20T12:00:00Z",
        }

        response = client.post(
            "/quiz/grade-answer",
            json={
                "quiz_id": "quiz_grade",
                "question_id": 1,
                "student_answer": "B",
                "question_type": "mcq",
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(data["grading"]["is_correct"])
        self.assertEqual(data["grading"]["score"], 1.0)

if __name__ == "__main__":
    unittest.main()
