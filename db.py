import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path("vacancies.db")


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS vacancies (
                id TEXT PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                company TEXT,
                url TEXT NOT NULL,
                score INTEGER,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def is_seen(vacancy_id: str) -> bool:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT 1 FROM vacancies WHERE id = ?", (vacancy_id,))
        return cur.fetchone() is not None


def save_vacancy(
    vacancy_id: str,
    source: str,
    title: str,
    company: str,
    url: str,
    score: Optional[int],
    status: str,
) -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO vacancies (id, source, title, company, url, score, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vacancy_id,
                source,
                title,
                company,
                url,
                score,
                status,
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
