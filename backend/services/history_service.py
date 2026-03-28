"""
Сервис для работы с историей запросов
"""
import json
import threading
import uuid
from datetime import datetime
from typing import List

from backend.config import settings
from backend.models.schemas import HistoryItem


class HistoryService:
    """Управление историей запросов"""

    def __init__(self):
        self.history_file = settings.history_path
        self.max_items = settings.max_history_items
        self._file_lock = threading.Lock()
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        if not self.history_file.exists():
            self.history_file.parent.mkdir(parents=True, exist_ok=True)
            self.history_file.write_text("[]", encoding="utf-8")

    def _load_history(self) -> List[dict]:
        try:
            content = self.history_file.read_text(encoding="utf-8")
            return json.loads(content)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _save_history(self, history: List[dict]):
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self.history_file.write_text(
            json.dumps(history, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )

    def add_entry(
        self,
        request_type: str,
        request_summary: str,
        response_summary: str,
    ) -> HistoryItem:
        with self._file_lock:
            history = self._load_history()

            item = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now().isoformat(),
                "request_type": request_type,
                "request_summary": request_summary[:200],
                "response_summary": response_summary[:500],
            }

            history.insert(0, item)
            history = history[: self.max_items]

            self._save_history(history)

        return HistoryItem(**item)

    def get_history(self) -> List[HistoryItem]:
        with self._file_lock:
            history = self._load_history()
            return [HistoryItem(**item) for item in history]

    def clear_history(self):
        with self._file_lock:
            self._save_history([])


history_service = HistoryService()
