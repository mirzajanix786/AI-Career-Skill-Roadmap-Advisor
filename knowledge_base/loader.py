from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional


class CareerKnowledgeBase:
    """Loads and queries the structured JSON Career Knowledge Base."""

    def __init__(self, json_path: Optional[str] = None) -> None:
        base_dir = os.path.dirname(__file__)
        self.json_path = json_path or os.path.join(base_dir, "careers.json")
        with open(self.json_path, "r", encoding="utf-8") as f:
            self._careers: Dict[str, Dict[str, Any]] = json.load(f)

    def list_careers(self) -> List[str]:
        return list(self._careers.keys())

    def get_career(self, name: str) -> Optional[Dict[str, Any]]:
        if not name:
            return None
        if name in self._careers:
            return self._careers[name]
        lowered = name.strip().lower()
        for key, value in self._careers.items():
            if key.lower() == lowered or lowered in key.lower() or key.lower() in lowered:
                return value
        return None

    def match_best_career(self, target_career: str, interests: str = "") -> Dict[str, Any]:
        """Return the closest matching career profile from the knowledge base."""
        direct = self.get_career(target_career)
        if direct:
            return direct
        combined = f"{target_career} {interests}".lower()
        for key, profile in self._careers.items():
            tokens = [t for t in key.lower().replace("/", " ").split() if len(t) > 2]
            if any(tok in combined for tok in tokens):
                return profile
        return self._careers["Software Developer"]

    def get_all_careers(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._careers)
