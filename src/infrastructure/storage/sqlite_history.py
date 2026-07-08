"""SQLite-based history repository."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

from loguru import logger

from src.domain.interfaces.history_repository import IHistoryRepository
from src.domain.models.transcription import Transcription, TranscriptionSegment


class SQLiteHistoryRepository(IHistoryRepository):
    """History storage using SQLite.

    Provides persistent storage of transcription history
    with full-text search capabilities.
    """

    def __init__(self, db_path: str = "data/voice2cursor.db") -> None:
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS transcriptions (
                    id TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    language TEXT DEFAULT 'en',
                    confidence REAL DEFAULT 0.0,
                    timestamp TEXT NOT NULL,
                    duration_seconds REAL DEFAULT 0.0,
                    provider TEXT DEFAULT '',
                    segments TEXT DEFAULT '[]',
                    word_count INTEGER DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON transcriptions(timestamp)
            """)
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS transcriptions_fts
                USING fts5(text, content='transcriptions', content_rowid='rowid')
            """)
            conn.commit()
        logger.info(f"History database initialized at {self._db_path}")

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection."""
        conn = sqlite3.connect(str(self._db_path))
        conn.row_factory = sqlite3.Row
        return conn

    async def save(self, transcription: Transcription) -> str:
        """Save transcription to history."""
        segments_json = json.dumps([
            {
                "text": s.text,
                "start_time": s.start_time,
                "end_time": s.end_time,
                "confidence": s.confidence,
                "language": s.language,
            }
            for s in transcription.segments
        ])

        with self._get_connection() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO transcriptions
                   (id, text, language, confidence, timestamp, duration_seconds, provider, segments, word_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    transcription.id,
                    transcription.text,
                    transcription.language,
                    transcription.confidence,
                    transcription.timestamp.isoformat(),
                    transcription.duration_seconds,
                    transcription.provider,
                    segments_json,
                    transcription.word_count,
                ),
            )
            # Update FTS index
            conn.execute(
                "INSERT INTO transcriptions_fts(rowid, text) VALUES (last_insert_rowid(), ?)",
                (transcription.text,),
            )
            conn.commit()

        logger.debug(f"Saved transcription {transcription.id}")
        return transcription.id

    async def get_by_id(self, transcription_id: str) -> Transcription | None:
        """Get transcription by ID."""
        with self._get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM transcriptions WHERE id = ?",
                (transcription_id,),
            ).fetchone()

        if row:
            return self._row_to_transcription(row)
        return None

    async def get_all(self, limit: int = 100, offset: int = 0) -> list[Transcription]:
        """Get all transcriptions with pagination."""
        with self._get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM transcriptions ORDER BY timestamp DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()

        return [self._row_to_transcription(row) for row in rows]

    async def search(self, query: str, limit: int = 50) -> list[Transcription]:
        """Full-text search in transcriptions."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT t.* FROM transcriptions t
                   JOIN transcriptions_fts fts ON t.rowid = fts.rowid
                   WHERE transcriptions_fts MATCH ?
                   ORDER BY t.timestamp DESC LIMIT ?""",
                (query, limit),
            ).fetchall()

        return [self._row_to_transcription(row) for row in rows]

    async def get_by_date_range(
        self, start: datetime, end: datetime
    ) -> list[Transcription]:
        """Get transcriptions by date range."""
        with self._get_connection() as conn:
            rows = conn.execute(
                """SELECT * FROM transcriptions
                   WHERE timestamp BETWEEN ? AND ?
                   ORDER BY timestamp DESC""",
                (start.isoformat(), end.isoformat()),
            ).fetchall()

        return [self._row_to_transcription(row) for row in rows]

    async def delete(self, transcription_id: str) -> bool:
        """Delete a transcription."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM transcriptions WHERE id = ?",
                (transcription_id,),
            )
            conn.commit()
            return cursor.rowcount > 0

    async def delete_all(self) -> int:
        """Delete all transcriptions."""
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM transcriptions")
            conn.execute("DELETE FROM transcriptions_fts")
            conn.commit()
            return cursor.rowcount

    async def get_count(self) -> int:
        """Get total count."""
        with self._get_connection() as conn:
            row = conn.execute("SELECT COUNT(*) as count FROM transcriptions").fetchone()
            return row["count"] if row else 0

    async def export_all(self, format: str = "json") -> str:
        """Export all history."""
        transcriptions = await self.get_all(limit=10000)

        if format == "json":
            data = [
                {
                    "id": t.id,
                    "text": t.text,
                    "timestamp": t.timestamp.isoformat(),
                    "duration": t.duration_seconds,
                    "confidence": t.confidence,
                    "language": t.language,
                    "provider": t.provider,
                }
                for t in transcriptions
            ]
            return json.dumps(data, indent=2)
        elif format == "csv":
            lines = ["id,timestamp,text,duration,confidence,language,provider"]
            for t in transcriptions:
                text_escaped = t.text.replace('"', '""')
                lines.append(
                    f'"{t.id}","{t.timestamp.isoformat()}","{text_escaped}",'
                    f"{t.duration_seconds},{t.confidence},{t.language},{t.provider}"
                )
            return "\n".join(lines)
        else:  # txt
            lines = []
            for t in transcriptions:
                lines.append(f"[{t.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {t.text}")
            return "\n".join(lines)

    def _row_to_transcription(self, row: sqlite3.Row) -> Transcription:
        """Convert database row to Transcription model."""
        segments_data = json.loads(row["segments"]) if row["segments"] else []
        segments = [
            TranscriptionSegment(
                text=s["text"],
                start_time=s["start_time"],
                end_time=s["end_time"],
                confidence=s["confidence"],
                language=s.get("language", "en"),
            )
            for s in segments_data
        ]

        return Transcription(
            id=row["id"],
            text=row["text"],
            language=row["language"],
            confidence=row["confidence"],
            timestamp=datetime.fromisoformat(row["timestamp"]),
            duration_seconds=row["duration_seconds"],
            provider=row["provider"],
            segments=segments,
            is_final=True,
        )
