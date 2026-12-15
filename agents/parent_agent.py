from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from knowledge_base import CareerKnowledgeBase
from models import (
    REQUIRED_ROADMAP_KEYS,
    StudentProfile,
    validate_final_roadmap,
    validate_result_matches_profile,
)
from services import (
    analyze_career_fit,
    build_learning_resources,
    build_month_wise_roadmap,
    build_practical_projects,
    build_skill_gap_analysis,
    categorize_required_skills,
    validate_and_repair_roadmap,
)
from .base import AgentStatus, BaseAgent, LLMClient


def extract_json_object(raw: str) -> Dict[str, Any]:
    """Extract a JSON object from raw LLM output (handling optional markdown fences)."""
    cleaned = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
    if fenced:
        cleaned = fenced.group(1)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    return {}


class ParentAgent(BaseAgent):
    """Parent Agent — Career Coordinator (Main Supervisor & Controller)."""

    def __init__(self, llm: LLMClient, kb: CareerKnowledgeBase | None = None) -> None:
        super().__init__(
            name="Parent Agent",
            role="Career Coordinator (Supervisor)",
            system_prompt=(
                "You are the Parent Agent (Career Coordinator) in a strict 3-agent hierarchical "
                "AI Career & Skill Roadmap Advisor. You validate the student's profile, divide the "
                "task between Child Agent 1 (Career & Skills Analyst) and Child Agent 2 (Career Planner "
                "& Reviewer), monitor and guide their collaboration, resolve conflicts, and produce "
                "a validated, personalized 13-section career roadmap JSON. Never invent URLs, "
                "certifications, salaries, or job-market statistics."
            ),
            llm=llm,
        )
        self.kb = kb or CareerKnowledgeBase()

    def validate_and_decompose(self, profile: StudentProfile) -> Dict[str, Any]:
        """Validate student profile, match knowledge base, and delegate subtasks."""
        errors = profile.validate()
        if errors:
            raise ValueError("Invalid student profile: " + "; ".join(errors))

        self.set_state(AgentStatus.WORKING, "Validating student profile and delegating subtasks")
        kb_career = self.kb.match_best_career(profile.target_career, ", ".join(profile.career_interests))
        all_careers = self.kb.list_careers()

        prompt = (
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Matched Knowledge Base Career: {kb_career['title']}\n"
            f"Available Knowledge Base Careers: {', '.join(all_careers)}\n\n"
            "Break this career-advising task into two specialized subtasks:\n"
            "- Child Agent 1 (Career & Skills Analyst): Analyze education, interests, target career, "
            "alternative careers, required technical & soft skills, and resource fit.\n"
            "- Child Agent 2 (Career Planner & Reviewer): Independently evaluate profile & time budget, "
            "perform skill gap analysis, design a realistic month-wise roadmap, suggest practical projects, "
            "and peer-review Child Agent 1.\n\n"
            "Return ONLY valid JSON with keys:\n"
            '{"profile_assessment": "...", "child_1_subtask": "...", "child_1_instructions": "...", '
            '"child_2_subtask": "...", "child_2_instructions": "..."}'
        )
        raw = self.ask(prompt, role_hint="career_parent_plan", temperature=0.4)
        parsed = extract_json_object(raw)

        required = [
            "profile_assessment",
            "child_1_subtask",
            "child_1_instructions",
            "child_2_subtask",
            "child_2_instructions",
        ]
        if all(isinstance(parsed.get(k), str) and parsed[k].strip() for k in required):
            return {
                "profile_assessment": parsed["profile_assessment"].strip(),
                "child_1_subtask": parsed["child_1_subtask"].strip(),
                "child_1_instructions": parsed["child_1_instructions"].strip(),
                "child_2_subtask": parsed["child_2_subtask"].strip(),
                "child_2_instructions": parsed["child_2_instructions"].strip(),
                "kb_career": kb_career,
            }

        return {
            "profile_assessment": (
                f"Validated profile for {profile.student_name or 'Student'} ({profile.education_level} in "
                f"{profile.field_of_study}) targeting {profile.target_career} with "
                f"{profile.hours_per_day} hrs/day over {profile.duration_months} months."
            ),
            "child_1_subtask": f"Analyze career fit, alternatives, required skills, and resources for {profile.target_career}.",
            "child_1_instructions": "Compare the student's current skills and interests against career requirements.",
            "child_2_subtask": (
                f"Perform skill gap analysis, build a {profile.duration_months}-month roadmap "
                f"({profile.hours_per_day} hrs/day), suggest projects, and review Child Agent 1."
            ),
            "child_2_instructions": "Keep pacing realistic for the student's available hours and flag any gaps.",
            "kb_career": kb_career,
        }

    def provide_guidance(
        self,
        profile: StudentProfile,
        child1_improved: str,
        child2_proposal: str,
        peer_feedback: str,
    ) -> str:
        """Monitor collaboration and issue supervisory guidance to resolve conflicts or gaps."""
        self.set_state(AgentStatus.REVIEWING, "Evaluating child outputs and issuing guidance")
        prompt = (
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Child Agent 1 Improved Report:\n{child1_improved}\n\n"
            f"Child Agent 2 Peer Feedback:\n{peer_feedback}\n\n"
            f"Child Agent 2 Roadmap Proposal:\n{child2_proposal}\n\n"
            "As the Parent Career Coordinator, evaluate both outputs, resolve any conflicting or "
            "incomplete recommendations, and state concise supervisory guidance (3-4 sentences)."
        )
        return self.ask(prompt, role_hint="career_parent_guidance", temperature=0.4)

    def synthesize_final_roadmap(
        self,
        profile: StudentProfile,
        kb_career: Dict[str, Any],
        profile_assessment: str,
        child1_improved: str,
        child2_proposal: str,
        peer_feedback: str,
        guidance: str,
    ) -> Dict[str, Any]:
        """Generate and validate the 13-section personalized career roadmap JSON."""
        self.set_state(AgentStatus.REVIEWING, "Synthesizing and validating final 13-section roadmap")
        verified_resources = kb_career.get("verified_learning_resources", [])

        prompt = (
            f"Student Profile:\n{profile.to_prompt_text()}\n\n"
            f"Parent Assessment:\n{profile_assessment}\n\n"
            f"Child Agent 1 Improved Career & Skills Report:\n{child1_improved}\n\n"
            f"Child Agent 2 Peer Feedback:\n{peer_feedback}\n\n"
            f"Child Agent 2 Roadmap Proposal:\n{child2_proposal}\n\n"
            f"Parent Supervisory Guidance:\n{guidance}\n\n"
            f"Verified Knowledge Base Resources (USE ONLY THESE EXACT URLs, DO NOT INVENT ANY URLs):\n"
            f"{json.dumps(verified_resources, indent=2)}\n\n"
            "Produce ONLY valid JSON with these EXACT 13 keys:\n"
            "{\n"
            '  "student_profile_summary": "string",\n'
            '  "recommended_career": "string",\n'
            '  "alternative_career_options": [{"career": "...", "reason": "..."}],\n'
            '  "why_this_career_matches": "string",\n'
            '  "required_skills": {"technical": ["..."], "soft": ["..."]},\n'
            '  "skill_gap_analysis": [{"skill": "...", "current_level": "...", "target_level": "...", "priority": "High|Medium|Low", "gap_note": "..."}],\n'
            '  "priority_learning_path": ["Step 1...", "Step 2..."],\n'
            f'  "month_wise_roadmap": [{{"month": "Month 1", "focus": "...", "topics": ["..."], "milestone": "..."}}],\n'
            '  "practical_projects": [{"title": "...", "description": "...", "skills": ["..."]}],\n'
            '  "learning_resources": {"verified_resources": [], "ai_suggested_topics": ["..."]},\n'
            '  "portfolio_github_guidance": "string",\n'
            '  "cv_interview_preparation": "string",\n'
            '  "next_steps": ["..."]\n'
            "}\n"
            f"IMPORTANT: month_wise_roadmap MUST have {profile.duration_months} monthly entries (or clear bi-monthly/monthly phases covering all {profile.duration_months} months) tailored to {profile.hours_per_day} hrs/day. "
            "Do NOT invent URLs, salaries, certifications, or market statistics."
        )

        raw = self.ask(prompt, role_hint="career_parent_final", temperature=0.4)
        parsed = extract_json_object(raw)

        fallback = self._build_personalized_fallback(profile, kb_career, child1_improved, child2_proposal)
        merged: Dict[str, Any] = {}
        for key in REQUIRED_ROADMAP_KEYS:
            val = parsed.get(key)
            if val and not (isinstance(val, (str, list, dict)) and len(val) == 0):
                merged[key] = val
            else:
                merged[key] = fallback[key]

        # Always enforce verified URLs from Knowledge Base (never invented URLs)
        res_block = merged.get("learning_resources", {})
        if not isinstance(res_block, dict):
            res_block = {}
        res_block["verified_resources"] = verified_resources
        if not res_block.get("ai_suggested_topics"):
            res_block["ai_suggested_topics"] = fallback["learning_resources"]["ai_suggested_topics"]
        merged["learning_resources"] = res_block

        # Always run 12-point final AI report validation & repair before returning
        merged, _validation_notes = validate_and_repair_roadmap(merged, profile, kb_career, self.kb)

        missing = validate_final_roadmap(merged)
        if missing:
            raise ValueError(f"Final roadmap validation failed; missing sections: {missing}")

        # Ensure student name & target career are explicitly grounded in the final result
        mismatches = validate_result_matches_profile(merged, profile)
        if mismatches:
            merged["student_profile_summary"] = fallback["student_profile_summary"]
            merged["recommended_career"] = fallback["recommended_career"]
            mismatches = validate_result_matches_profile(merged, profile)
            if mismatches:
                raise ValueError("Final roadmap does not match submitted profile: " + "; ".join(mismatches))

        self.set_state(AgentStatus.COMPLETED, "Final personalized career roadmap delivered")
        return merged

    def _build_personalized_fallback(
        self,
        profile: StudentProfile,
        kb_career: Dict[str, Any],
        child1_report: str,
        child2_proposal: str,
    ) -> Dict[str, Any]:
        """Construct a dynamic, profile-specific 13-section roadmap using the roadmap engine."""
        name = profile.student_name.strip() or "Student"
        career_title = kb_career["title"]

        skills_block = categorize_required_skills(profile, kb_career)
        gaps = build_skill_gap_analysis(profile, kb_career)
        fit = analyze_career_fit(profile, self.kb, kb_career, gaps)
        months = build_month_wise_roadmap(profile, kb_career)
        projects = build_practical_projects(profile, kb_career)
        resources = build_learning_resources(profile, kb_career, gaps)

        priority_skills = [g["skill"] for g in gaps if g["gap_level"] == "High"] + [
            g["skill"] for g in gaps if g["gap_level"] == "Medium"
        ]
        if not priority_skills:
            priority_skills = [g["skill"] for g in gaps]

        first_skill = priority_skills[0] if priority_skills else skills_block["technical"][0]
        first_project = projects[0]["title"] if projects else f"{career_title} Starter Project"

        next_steps = [
            f"Schedule your {profile.hours_per_day}-hour daily study block ({profile.study_days_per_week} days/week).",
            f"Start with your top-priority skill: {first_skill}.",
            f"Complete Month 1 objective: {months[0]['focus']}.",
            f"Initialize your first GitHub repository for: {months[0]['mini_project']}.",
        ]
        if "Not Sure" in profile.overall_proficiency():
            next_steps.insert(
                0,
                f"Complete a 30-minute self-assessment on {first_skill} before starting Month 1 so your starting baseline is verified.",
            )

        return {
            "student_profile_summary": (
                f"{name} ({profile.education_level} in {profile.field_of_study}) has existing skills in "
                f"{', '.join(profile.current_skills)} ({profile.overall_proficiency()} overall), "
                f"interests in {', '.join(profile.career_interests)}, and an available schedule of "
                f"{profile.schedule_summary()} with preference '{profile.resource_preference}'."
            ),
            "recommended_career": fit["recommended_career"],
            "alternative_career_options": fit["alternative_career_options"],
            "why_this_career_matches": fit["why_this_career_matches"],
            "required_skills": skills_block,
            "skill_gap_analysis": gaps,
            "priority_learning_path": [
                f"Priority {i + 1}: {s}" for i, s in enumerate(priority_skills[:6])
            ],
            "month_wise_roadmap": months,
            "practical_projects": projects,
            "learning_resources": resources,
            "portfolio_github_guidance": (
                f"Build and publish 2-3 {career_title} repositories on GitHub ({', '.join(p['title'] for p in projects[:2])}). "
                "Each repository should include: a clear README with problem statement and architecture diagram, "
                "reproducible setup instructions (requirements.txt), screenshots/sample outputs, and basic automated tests."
            ),
            "cv_interview_preparation": (
                f"CV Guidance: List verified technical skills ({', '.join(profile.current_skills)} plus newly mastered "
                f"{career_title} tools) and describe your roadmap projects with concrete deliverables—never invent work "
                "experience.\n\n"
                f"Interview Preparation: Practice beginner, intermediate, and project-defense questions on "
                f"{', '.join(priority_skills[:4])}, trade-offs you made in {first_project}, and debugging steps."
            ),
            "next_steps": next_steps,
        }
