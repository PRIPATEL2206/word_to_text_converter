"""History repository interface."""
from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime

from src.domain.models.transcription import Transcription


class IHistoryRepository(ABC):
    """Abstract interface for transcription history storage."""

    @abstractmethod
    async def save(self, transcription: Transcription) -> str:
        """Save a transcription to history.

        Returns:
            The ID of the saved record.
        """
        ...

    @abstractmethod
    async def get_by_id(self, transcription_id: str) -> Transcription | None:
        """Get a specific transcription by ID."""
        ...

    @abstractmethod
    async def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Transcription]:
        """Get all transcriptions with pagination."""
        ...

    @abstractmethod
    async def search(self, query: str, limit: int = 50) -> list[Transcription]:
        """Search transcriptions by text content."""
        ...

    @abstractmethod
    async def get_by_date_range(
        self,
        start: datetime,
        end: datetime,
    ) -> list[Transcription]:
        """Get transcriptions within a date range."""
        ...

    @abstractmethod
    async def delete(self, transcription_id: str) -> bool:
        """Delete a transcription by ID."""
        ...

    @abstractmethod
    async def delete_all(self) -> int:
        """Delete all transcriptions. Returns count deleted."""
        ...

    @abstractmethod
    async def get_count(self) -> int:
        """Get total number of stored transcriptions."""
        ...

    @abstractmethod
    async def export_all(self, format: str = "json") -> str:
        """Export all history in given format (json, csv, txt)."""
        ...
