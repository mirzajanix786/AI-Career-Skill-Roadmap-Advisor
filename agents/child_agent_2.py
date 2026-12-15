from __future__ import annotations

import json
from typing import Any, Dict

from models import StudentProfile
from .base import AgentStatus, BaseAgent, LLMClient


class ChildAgent2(BaseAgent):
    """Child Agent 2 — Career Planner & Reviewer."""

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="Child Agent 2",
            role="Career Planner & Reviewer",
            system_prompt=(
                "You are Child Agent 2 (Career Planner & Reviewer), working under the Parent Agent. "
                "Independently evaluate the student's profile and available learning time, review "
                "Child Agent 1's career analysis to spot missing skills or unrealistic recommendations, "
                "perform a concrete skill gap analysis, design a realistic month-wise learning sequence, "
                "suggest practical portfolio projects, and send constructive peer feedback."
            ),
            llm=llm,
        )

    def review_and_plan(
        self,
        profile: StudentProfile,
        kb_career: Dict[str, Any],
        subtask: str,
        instructions: str,
        child1_report: str,
        child1_message: str,
    ) -> Dict[str, str]:
        """Independently evaluate profile, review Child 1, and produce feedback + roadmap proposal."""
        self.set_state(AgentStatus.REVIEWING, "Reviewing Child Agent 1 & planning skill gap roadmap")
        prompt = (
            f"Subtask: {subtask}\n"
            f"Parent Instructions: {instructions}\n\n"
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Knowledge Base Sequence & Projects for {kb_career['title']}:\n"
            f"Sequence: {json.dumps(kb_career['beginner_learning_sequence'])}\n"
            f"Projects: {json.dumps(kb_career['suggested_practical_projects'])}\n\n"
            f"Message from Child Agent 1:\n{child1_message}\n\n"
            f"Child Agent 1's Career & Skills Analysis:\n{child1_report}\n\n"
            "Produce two clearly separated sections:\n"
            "=== PEER FEEDBACK FOR CHILD AGENT 1 ===\n"
            "(Identify missing skills, any unrealistic recommendations given the student's "
            f"{profile.hours_per_day} hrs/day and {profile.duration_months}-month timeline, and specific improvements.)\n\n"
            "=== ROADMAP PROPOSAL FOR PARENT AGENT ===\n"
            "(Provide a structured skill gap analysis with High/Medium/Low priorities, a realistic "
            f"{profile.duration_months}-month learning sequence, and 2-3 practical portfolio projects.)"
        )
        raw = self.ask(prompt, role_hint="career_child2_review_plan", temperature=0.5)

        if "=== ROADMAP PROPOSAL FOR PARENT AGENT ===" in raw:
            parts = raw.split("=== ROADMAP PROPOSAL FOR PARENT AGENT ===", 1)
            feedback = parts[0].replace("=== PEER FEEDBACK FOR CHILD AGENT 1 ===", "").strip()
            proposal = parts[1].strip()
        else:
            feedback = (
                f"Peer Feedback for Child Agent 1 ({profile.target_career}): Verify pacing against "
                f"{profile.hours_per_day} hrs/day over {profile.duration_months} months (~{profile.total_available_hours()} hrs total), "
                "and prioritize high-impact missing skills before advanced topics."
            )
            proposal = raw.strip()

        self.set_state(AgentStatus.COMPLETED, "Sent peer feedback & roadmap proposal to Parent Agent")
        return {"peer_feedback": feedback, "roadmap_proposal": proposal}
