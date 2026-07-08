"""Tests for history repository."""
import pytest
import asyncio
from datetime import datetime, timedelta

from src.infrastructure.storage.sqlite_history import SQLiteHistoryRepository
from src.domain.models.transcription import Transcription, TranscriptionSegment


@pytest.fixture
def history_repo(tmp_path):
    """Create a temporary history repository."""
    db_path = str(tmp_path / "test_history.db")
    return SQLiteHistoryRepository(db_path=db_path)


@pytest.fixture
def sample_transcription():
    """Create a sample transcription."""
    return Transcription(
        text="hello world test",
        segments=[
            TranscriptionSegment(
                text="hello world test",
                start_time=0.0,
                end_time=1.5,
                confidence=0.92,
            )
        ],
        language="en",
        confidence=0.92,
        duration_seconds=1.5,
        provider="faster_whisper",
        is_final=True,
    )


class TestSQLiteHistoryRepository:
    """Tests for SQLite history storage."""

    @pytest.mark.asyncio
    async def test_save_and_retrieve(self, history_repo, sample_transcription):
        await history_repo.save(sample_transcription)

        result = await history_repo.get_by_id(sample_transcription.id)
        assert result is not None
        assert result.text == "hello world test"
        assert result.confidence == 0.92

    @pytest.mark.asyncio
    async def test_get_all(self, history_repo):
        for i in range(5):
            t = Transcription(text=f"text {i}", provider="test")
            await history_repo.save(t)

        results = await history_repo.get_all()
        assert len(results) == 5

    @pytest.mark.asyncio
    async def test_get_all_with_pagination(self, history_repo):
        for i in range(10):
            t = Transcription(text=f"text {i}", provider="test")
            await history_repo.save(t)

        page1 = await history_repo.get_all(limit=5, offset=0)
        page2 = await history_repo.get_all(limit=5, offset=5)

        assert len(page1) == 5
        assert len(page2) == 5

    @pytest.mark.asyncio
    async def test_search(self, history_repo):
        await history_repo.save(Transcription(text="hello world", provider="test"))
        await history_repo.save(Transcription(text="goodbye world", provider="test"))
        await history_repo.save(Transcription(text="hello python", provider="test"))

        results = await history_repo.search("hello")
        assert len(results) >= 1

    @pytest.mark.asyncio
    async def test_delete(self, history_repo, sample_transcription):
        await history_repo.save(sample_transcription)

        deleted = await history_repo.delete(sample_transcription.id)
        assert deleted is True

        result = await history_repo.get_by_id(sample_transcription.id)
        assert result is None

    @pytest.mark.asyncio
    async def test_delete_all(self, history_repo):
        for i in range(3):
            await history_repo.save(Transcription(text=f"text {i}", provider="test"))

        count = await history_repo.delete_all()
        assert count == 3

        total = await history_repo.get_count()
        assert total == 0

    @pytest.mark.asyncio
    async def test_get_count(self, history_repo):
        assert await history_repo.get_count() == 0

        await history_repo.save(Transcription(text="test", provider="test"))
        assert await history_repo.get_count() == 1

    @pytest.mark.asyncio
    async def test_export_json(self, history_repo):
        await history_repo.save(Transcription(text="test export", provider="test"))

        export = await history_repo.export_all(format="json")
        assert "test export" in export

    @pytest.mark.asyncio
    async def test_export_csv(self, history_repo):
        await history_repo.save(Transcription(text="csv test", provider="test"))

        export = await history_repo.export_all(format="csv")
        assert "csv test" in export
        assert "id,timestamp" in export
