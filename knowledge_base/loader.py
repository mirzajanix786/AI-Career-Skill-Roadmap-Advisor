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
            return dict(self._careers[name])
        lowered = name.strip().lower()
        for key, value in self._careers.items():
            if key.lower() == lowered:
                return dict(value)
        return None

    def match_best_career(self, target_career: str, interests: str = "") -> Dict[str, Any]:
        """
        Return the exact Knowledge Base career if found, or synthesize a custom-career
        context backed by the closest supporting Knowledge Base profile.
        """
        direct = self.get_career(target_career)
        if direct:
            direct["is_custom_career"] = False
            return direct

        combined = f"{target_career} {interests}".lower()
        # Heuristic matching to find the closest supporting KB profile
        keyword_map = [
            (("healthcare", "climate", "data scientist", "data science", "research"), "Data Scientist"),
            (("ai", "llm", "ml", "nlp", "vision", "automation", "robotics"), "AI Engineer"),
            (("full stack", "fullstack", "next.js", "react", "web"), "Full Stack Developer"),
            (("e-commerce", "ecommerce", "business", "financial", "marketing", "product", "analyst"), "Data Analyst"),
            (("cyber", "security"), "Cybersecurity Analyst"),
            (("cloud", "devops"), "Cloud Engineer"),
            (("ui", "ux", "design", "graphic"), "UI/UX Designer"),
        ]
        supporting_key = "Software Developer"
        for tokens, kb_key in keyword_map:
            if any(tok in combined for tok in tokens) and kb_key in self._careers:
                supporting_key = kb_key
                break

        base = dict(self._careers[supporting_key])
        base["title"] = target_career.strip() or supporting_key
        base["supporting_kb_career"] = supporting_key
        base["is_custom_career"] = True
        return base

    def get_all_careers(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._careers)
