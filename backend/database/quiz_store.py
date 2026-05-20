import json
import sqlite3
from typing import Any, Dict, Optional

from backend.config import settings


class QuizStore:
    """SQLite-backed quiz storage so submissions work after server restart."""

    def __init__(self) -> None:
        self.db_path = settings.BASE_DIR / "quiz_data.db"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS quizzes (
                    quiz_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    difficulty TEXT NOT NULL,
                    question_type TEXT NOT NULL,
                    questions_json TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
                """
            )

    def save(self, quiz_id: str, data: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO quizzes
                (quiz_id, topic, difficulty, question_type, questions_json, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    quiz_id,
                    data["topic"],
                    data["difficulty"],
                    data["question_type"],
                    json.dumps(data["questions"]),
                    data["timestamp"],
                ),
            )

    def get(self, quiz_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,)
            ).fetchone()
        if not row:
            return None
        return {
            "questions": json.loads(row["questions_json"]),
            "topic": row["topic"],
            "difficulty": row["difficulty"],
            "question_type": row["question_type"],
            "timestamp": row["timestamp"],
        }

    def __contains__(self, quiz_id: str) -> bool:
        return self.get(quiz_id) is not None

    def __setitem__(self, quiz_id: str, data: Dict[str, Any]) -> None:
        self.save(quiz_id, data)

    def __getitem__(self, quiz_id: str) -> Dict[str, Any]:
        data = self.get(quiz_id)
        if data is None:
            raise KeyError(quiz_id)
        return data
