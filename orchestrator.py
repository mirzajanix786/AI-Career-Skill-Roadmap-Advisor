from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional
import uuid

from agents import (
    AgentMessage,
    AgentStatus,
    ChildAgent1,
    ChildAgent2,
    LLMClient,
    ParentAgent,
)
from knowledge_base import CareerKnowledgeBase
from models import StudentProfile


@dataclass
class CareerWorkflowResult:
    """Complete execution trace and 13-section roadmap output."""

    run_id: str
    profile: StudentProfile
    provider_used: str
    model_used: str
    fallback_notice: str
    profile_assessment: str
    child_1_subtask: str
    child_1_instructions: str
    child_2_subtask: str
    child_2_instructions: str
    child_1_initial_report: str
    child_1_to_2_message: str
    peer_feedback: str
    child_2_roadmap_proposal: str
    child_1_improved_report: str
    parent_guidance: str
    final_roadmap: Dict[str, Any]
    messages: List[AgentMessage] = field(default_factory=list)
    agent_snapshots: Dict[str, Dict[str, str]] = field(default_factory=dict)


class MultiAgentOrchestrator:
    """Coordinates the strict 3-agent Parent-Child Career & Skill Roadmap Advisor."""

    def __init__(
        self,
        llm_client: Optional[LLMClient] = None,
        kb: Optional[CareerKnowledgeBase] = None,
    ) -> None:
        self.llm = llm_client or LLMClient(mode="gemini")
        self.kb = kb or CareerKnowledgeBase()
        # Exactly three AI agents
        self.parent = ParentAgent(self.llm, self.kb)
        self.child1 = ChildAgent1(self.llm)
        self.child2 = ChildAgent2(self.llm)
        self.messages: List[AgentMessage] = []

    def get_agent_snapshots(self) -> Dict[str, Dict[str, str]]:
        """Return live state for the 3 agents."""
        return {
            "Parent Agent": {
                "role": self.parent.role,
                "status": self.parent.status,
                "activity": self.parent.current_activity,
                "last_output": self.parent.last_output,
            },
            "Child Agent 1": {
                "role": self.child1.role,
                "status": self.child1.status,
                "activity": self.child1.current_activity,
                "last_output": self.child1.last_output,
            },
            "Child Agent 2": {
                "role": self.child2.role,
                "status": self.child2.status,
                "activity": self.child2.current_activity,
                "last_output": self.child2.last_output,
            },
        }

    def _log(
        self,
        sender: str,
        receiver: str,
        message_type: str,
        content: str,
        on_update: Optional[Callable[[str, Dict[str, Dict[str, str]], List[AgentMessage]], None]] = None,
        stage_label: str = "",
    ) -> None:
        self.messages.append(
            AgentMessage(
                sender=sender,
                receiver=receiver,
                message_type=message_type,
                content=content,
            )
        )
        if on_update:
            on_update(stage_label, self.get_agent_snapshots(), list(self.messages))

    def run(
        self,
        profile: StudentProfile,
        on_update: Optional[Callable[[str, Dict[str, Dict[str, str]], List[AgentMessage]], None]] = None,
    ) -> CareerWorkflowResult:
        """Execute the 7-step Parent-Child career advising workflow."""
        self.messages = []
        self.parent.set_state(AgentStatus.IDLE, "Received student profile")
        self.child1.set_state(AgentStatus.IDLE, "Waiting for Parent Agent assignment")
        self.child2.set_state(AgentStatus.IDLE, "Waiting for Parent Agent assignment")

        # 1. Parent receives & validates student profile
        self._log(
            "User",
            "Parent Agent",
            "STUDENT_PROFILE",
            profile.to_prompt_text(),
            on_update,
            "1/7 Validating student profile",
        )
        plan = self.parent.validate_and_decompose(profile)
        kb_career = plan["kb_career"]

        # 2. Parent assigns separate tasks to both child agents
        self._log(
            "Parent Agent",
            "Child Agent 1",
            "INSTRUCTION",
            f"**Subtask:** {plan['child_1_subtask']}\n\n**Instructions:** {plan['child_1_instructions']}",
            on_update,
            "2/7 Assigning career analysis to Child Agent 1",
        )
        self._log(
            "Parent Agent",
            "Child Agent 2",
            "INSTRUCTION",
            f"**Subtask:** {plan['child_2_subtask']}\n\n**Instructions:** {plan['child_2_instructions']}",
            on_update,
            "2/7 Assigning skill gap & planning to Child Agent 2",
        )

        # 3. Child Agent 1 produces career & skills analysis and shares with Child Agent 2
        child1_initial = self.child1.analyze_career_and_skills(
            profile, kb_career, plan["child_1_subtask"], plan["child_1_instructions"]
        )
        self._log(
            "Child Agent 1",
            "Parent Agent",
            "CAREER_ANALYSIS",
            child1_initial,
            on_update,
            "3/7 Child Agent 1 completed initial career analysis",
        )

        child1_to_2 = self.child1.share_with_child2(profile, child1_initial)
        self._log(
            "Child Agent 1",
            "Child Agent 2",
            "COLLABORATION_REQUEST",
            child1_to_2,
            on_update,
            "3/7 Child Agent 1 shared findings with Child Agent 2",
        )

        # 4. Child Agent 2 evaluates analysis, sends peer feedback & prepares roadmap proposal
        c2_result = self.child2.review_and_plan(
            profile=profile,
            kb_career=kb_career,
            subtask=plan["child_2_subtask"],
            instructions=plan["child_2_instructions"],
            child1_report=child1_initial,
            child1_message=child1_to_2,
        )
        peer_feedback = c2_result["peer_feedback"]
        child2_proposal = c2_result["roadmap_proposal"]

        self._log(
            "Child Agent 2",
            "Child Agent 1",
            "PEER_FEEDBACK",
            peer_feedback,
            on_update,
            "4/7 Child Agent 2 sent peer feedback to Child Agent 1",
        )
        self._log(
            "Child Agent 2",
            "Parent Agent",
            "ROADMAP_PROPOSAL",
            child2_proposal,
            on_update,
            "4/7 Child Agent 2 submitted roadmap proposal to Parent",
        )

        # 5. Child Agent 1 responds to feedback and improves its report
        child1_improved = self.child1.improve_from_feedback(profile, child1_initial, peer_feedback)
        self._log(
            "Child Agent 1",
            "Parent Agent",
            "IMPROVED_ANALYSIS",
            child1_improved,
            on_update,
            "5/7 Child Agent 1 submitted improved report",
        )

        # 6. Parent reviews both outputs and sends guidance
        guidance = self.parent.provide_guidance(profile, child1_improved, child2_proposal, peer_feedback)
        self._log(
            "Parent Agent",
            "Child Agent 1 & Child Agent 2",
            "GUIDANCE",
            guidance,
            on_update,
            "6/7 Parent Agent reviewed both reports",
        )

        # 7. Parent generates & validates final 13-section personalized roadmap
        final_roadmap = self.parent.synthesize_final_roadmap(
            profile=profile,
            kb_career=kb_career,
            profile_assessment=plan["profile_assessment"],
            child1_improved=child1_improved,
            child2_proposal=child2_proposal,
            peer_feedback=peer_feedback,
            guidance=guidance,
        )
        self._log(
            "Parent Agent",
            "User",
            "FINAL_ROADMAP",
            f"Generated 13-section personalized roadmap for **{final_roadmap['recommended_career']}**.",
            on_update,
            "7/7 Final personalized roadmap ready",
        )

        model_used = (
            self.llm.gemini_model
            if self.llm.last_provider == "gemini"
            else (self.llm.openai_model if self.llm.last_provider == "openai" else "Demo Mode")
        )

        return CareerWorkflowResult(
            run_id=uuid.uuid4().hex[:8],
            profile=profile,
            provider_used=self.llm.last_provider,
            model_used=model_used,
            fallback_notice=self.llm.fallback_notice,
            profile_assessment=plan["profile_assessment"],
            child_1_subtask=plan["child_1_subtask"],
            child_1_instructions=plan["child_1_instructions"],
            child_2_subtask=plan["child_2_subtask"],
            child_2_instructions=plan["child_2_instructions"],
            child_1_initial_report=child1_initial,
            child_1_to_2_message=child1_to_2,
            peer_feedback=peer_feedback,
            child_2_roadmap_proposal=child2_proposal,
            child_1_improved_report=child1_improved,
            parent_guidance=guidance,
            final_roadmap=final_roadmap,
            messages=list(self.messages),
            agent_snapshots=self.get_agent_snapshots(),
        )
