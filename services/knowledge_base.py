import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    def __init__(self, kb_path: str):
        self.kb_path = Path(kb_path)
        self._entries: list[dict] = []
        self._loaded = False

    def load(self) -> int:
        with open(self.kb_path, encoding="utf-8") as f:
            data = json.load(f)
        self._entries = data.get("entries", [])
        self._loaded = True
        logger.info("Knowledge base loaded: %d entries", len(self._entries))
        return len(self._entries)

    def reload(self) -> int:
        return self.load()

    def search(self, query: str) -> Optional[dict]:
        """Case-insensitive keyword search. Returns first matching entry or None."""
        query_lower = query.lower()
        for entry in self._entries:
            keywords = [k.lower() for k in entry.get("keywords", [])]
            if any(kw in query_lower or query_lower in kw for kw in keywords):
                return entry
        return None

    def get_all_commands(self) -> list[dict]:
        return [e for e in self._entries if e.get("category") == "commands"]

    def get_entry_by_id(self, entry_id: str) -> Optional[dict]:
        for entry in self._entries:
            if entry.get("id") == entry_id:
                return entry
        return None

    def get_all_entries(self) -> list[dict]:
        return list(self._entries)

    def format_entry(self, entry: dict) -> str:
        lines = [f"**{entry['title']}**\n", entry["short"]]
        details = entry.get("details", {})
        if details:
            lines.append("\n\n*Подробности:*")
            for key, val in details.items():
                lines.append(f"• `{key}` — {val}")
        return "\n".join(lines)
