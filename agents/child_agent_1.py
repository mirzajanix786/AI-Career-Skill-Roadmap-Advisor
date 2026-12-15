from __future__ import annotations

import json
from typing import Any, Dict

from models import StudentProfile
from .base import AgentStatus, BaseAgent, LLMClient


class ChildAgent1(BaseAgent):
    """Child Agent 1 — Career & Skills Analyst."""

    def __init__(self, llm: LLMClient) -> None:
        super().__init__(
            name="Child Agent 1",
            role="Career & Skills Analyst",
            system_prompt=(
                "You are Child Agent 1 (Career & Skills Analyst), working under the Parent Agent. "
                "Analyze the student's education, interests, existing skills, and target career. "
                "Identify suitable career options, required technical and soft skills, compare existing "
                "skills, and recommend learning resources from the provided Knowledge Base. "
                "Collaborate directly with Child Agent 2 and improve your report using peer feedback."
            ),
            llm=llm,
        )

    def analyze_career_and_skills(
        self,
        profile: StudentProfile,
        kb_career: Dict[str, Any],
        subtask: str,
        instructions: str,
    ) -> str:
        """Produce initial career and skills analysis."""
        self.set_state(AgentStatus.WORKING, "Analyzing career options, skills, and resources")
        prompt = (
            f"Subtask: {subtask}\n"
            f"Parent Instructions: {instructions}\n\n"
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Knowledge Base Career Data ({kb_career['title']}):\n"
            f"Description: {kb_career['description']}\n"
            f"Required Technical Skills: {', '.join(kb_career['required_technical_skills'])}\n"
            f"Required Soft Skills: {', '.join(kb_career['required_soft_skills'])}\n"
            f"Verified Resources: {json.dumps(kb_career['verified_learning_resources'])}\n\n"
            "Provide a detailed, personalized Career & Skills Analysis covering:\n"
            "1. Primary career fit & 2 realistic alternative careers\n"
            "2. Required technical & soft skills\n"
            "3. Comparison with student's current skills & proficiency\n"
            "4. Recommended verified resources (respecting their resource preference)"
        )
        return self.ask(prompt, role_hint="career_child1_analysis", temperature=0.5)

    def share_with_child2(self, profile: StudentProfile, child1_report: str) -> str:
        """Send findings directly to Child Agent 2 for peer review."""
        self.set_state(AgentStatus.COLLABORATING, "Sharing career analysis with Child Agent 2")
        prompt = (
            f"Student Target Career: {profile.target_career} | Time: {profile.hours_per_day} hrs/day "
            f"for {profile.duration_months} months.\n\n"
            f"My Career & Skills Analysis:\n{child1_report}\n\n"
            "Write a concise, direct message (3-4 sentences) to Child Agent 2 sharing your key career "
            "and skill findings and asking them to check for missing skills, unrealistic pacing, or "
            "project recommendations."
        )
        return self.ask(prompt, role_hint="career_child1_share", temperature=0.5)

    def improve_from_feedback(
        self,
        profile: StudentProfile,
        initial_report: str,
        peer_feedback: str,
    ) -> str:
        """Respond to Child Agent 2's peer feedback and improve the career & skills report."""
        self.set_state(AgentStatus.WORKING, "Improving career report using Child Agent 2 feedback")
        prompt = (
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Your Initial Career & Skills Report:\n{initial_report}\n\n"
            f"Peer Feedback from Child Agent 2:\n{peer_feedback}\n\n"
            "Respond directly to Child Agent 2's feedback and produce an improved, updated Career & "
            "Skills Report that addresses the missing skills, time constraints, and recommendations."
        )
        result = self.ask(prompt, role_hint="career_child1_improved", temperature=0.4)
        self.set_state(AgentStatus.COMPLETED, "Submitted improved career analysis to Parent Agent")
        return result
