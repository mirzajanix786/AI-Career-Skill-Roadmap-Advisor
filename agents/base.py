from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import json
import os
import re
import time
from typing import Optional, Tuple

from dotenv import load_dotenv

load_dotenv()


class LLMError(RuntimeError):
    """Raised when a strict live LLM mode fails (never silently replaced with Demo Mode)."""


class AgentStatus:
    """Standard lifecycle statuses for all three agents."""

    IDLE = "Idle"
    WORKING = "Working"
    COLLABORATING = "Collaborating"
    REVIEWING = "Reviewing"
    COMPLETED = "Completed"
    ERROR = "Error"


@dataclass
class AgentMessage:
    """Structured message exchanged between user and agents."""

    sender: str
    receiver: str
    message_type: str
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


class LLMClient:
    """Unified LLM client: Google Gemini (primary), OpenAI (optional), and Demo Mode."""

    def __init__(
        self,
        mode: str = "gemini",
        openai_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        openai_model: Optional[str] = None,
        gemini_model: Optional[str] = None,
    ) -> None:
        self.mode = mode.lower()
        self.openai_api_key = (openai_api_key or os.getenv("OPENAI_API_KEY") or "").strip()
        self.gemini_api_key = (gemini_api_key or os.getenv("GEMINI_API_KEY") or "").strip()
        self.openai_model = openai_model or os.getenv("OPENAI_MODEL") or "gpt-4o-mini"
        self.gemini_model = gemini_model or os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
        self.last_provider: str = self.resolve_provider()
        self.fallback_notice: str = ""

    @staticmethod
    def _is_valid_key(key: str, placeholder_prefix: str = "your_") -> bool:
        return bool(key) and not key.startswith(placeholder_prefix)

    def resolve_provider(self) -> str:
        """Select active provider based on mode and available API keys."""
        has_gemini = self._is_valid_key(self.gemini_api_key)
        has_openai = self._is_valid_key(self.openai_api_key)

        if self.mode == "demo":
            return "demo"
        if self.mode == "gemini":
            return "gemini"
        if self.mode == "openai":
            return "openai"

        # Auto mode: prefer Gemini, then OpenAI, then Demo
        if has_gemini:
            return "gemini"
        if has_openai:
            return "openai"
        return "demo"

    @staticmethod
    def _format_gemini_error(exc: Exception, model_name: str) -> str:
        """Convert raw SDK/HTTP exceptions into clear, actionable error messages."""
        msg = str(exc)
        upper = msg.upper()
        if "API_KEY_INVALID" in upper or "401" in msg or "403" in msg or "PERMISSION_DENIED" in upper:
            return (
                "Invalid Gemini API key. Please verify GEMINI_API_KEY in your .env file "
                "or sidebar configuration."
            )
        if "429" in msg or "RESOURCE_EXHAUSTED" in upper or "QUOTA" in upper:
            return (
                f"Gemini API quota limit reached for '{model_name}' (429 RESOURCE_EXHAUSTED). "
                "Please wait a moment, switch to another Flash model (e.g. gemini-3.5-flash-lite), "
                "or use Demo Mode for offline testing."
            )
        if "503" in msg or "UNAVAILABLE" in upper:
            return (
                f"Gemini model '{model_name}' is temporarily overloaded (503 UNAVAILABLE) "
                "after multiple retries. Please try again shortly."
            )
        if "404" in msg or "NOT_FOUND" in upper:
            return (
                f"Gemini model '{model_name}' was not found or is unsupported. "
                "Set GEMINI_MODEL=gemini-3.5-flash in .env."
            )
        return f"Gemini API error ({model_name}): {msg}"

    @staticmethod
    def _is_retryable_error(exc: Exception) -> bool:
        lower = str(exc).lower()
        return any(
            token in lower
            for token in ("503", "unavailable", "timed out", "timeout", "disconnected", "10060", "10054")
        )

    def _call_gemini_with_retry(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_attempts: int = 3,
    ) -> str:
        if not self._is_valid_key(self.gemini_api_key):
            raise LLMError(
                "GEMINI_API_KEY is missing. Add GEMINI_API_KEY to your .env file or enter it in the sidebar."
            )

        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.gemini_api_key)
        last_exc: Optional[Exception] = None

        for attempt in range(1, max_attempts + 1):
            try:
                resp = client.models.generate_content(
                    model=self.gemini_model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=temperature,
                    ),
                )
                text = (resp.text or "").strip()
                if not text:
                    raise LLMError(f"Gemini model '{self.gemini_model}' returned an empty response.")
                return text
            except Exception as exc:
                last_exc = exc
                if self._is_retryable_error(exc) and attempt < max_attempts:
                    time.sleep(2 * attempt)
                    continue
                raise LLMError(self._format_gemini_error(exc, self.gemini_model)) from exc

        raise LLMError(self._format_gemini_error(last_exc or RuntimeError("Unknown error"), self.gemini_model))

    def test_gemini_connection(self) -> Tuple[bool, str]:
        """Send a simple prompt to verify that a real Gemini response is received."""
        try:
            reply = self._call_gemini_with_retry(
                system_prompt="You are a helpful assistant.",
                user_prompt="Reply with exactly: GEMINI_CONNECTION_OK",
                temperature=0.0,
                max_attempts=2,
            )
            return True, f"Connected to {self.gemini_model}: {reply}"
        except Exception as exc:
            return False, str(exc)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        role_hint: str = "general",
        temperature: float = 0.5,
    ) -> str:
        """Generate a response from the configured LLM or Demo Mode."""
        provider = self.resolve_provider()
        self.last_provider = provider

        if provider == "gemini":
            try:
                return self._call_gemini_with_retry(system_prompt, user_prompt, temperature)
            except LLMError as exc:
                if self.mode == "gemini":
                    # Never silently switch to Demo Mode when Gemini-only mode is explicitly selected
                    raise
                self.fallback_notice = f"{exc} Switched to Demo Mode."
                self.last_provider = "demo"
                return self._demo_response(role_hint, user_prompt)

        if provider == "openai":
            if not self._is_valid_key(self.openai_api_key):
                if self.mode == "openai":
                    raise LLMError("OPENAI_API_KEY is missing.")
                self.last_provider = "demo"
                return self._demo_response(role_hint, user_prompt)
            try:
                from openai import OpenAI

                client = OpenAI(api_key=self.openai_api_key)
                resp = client.chat.completions.create(
                    model=self.openai_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                )
                return (resp.choices[0].message.content or "").strip()
            except Exception as exc:
                if self.mode == "openai":
                    raise LLMError(f"OpenAI API error: {exc}") from exc
                self.fallback_notice = f"OpenAI unavailable ({exc}); switched to Demo Mode."
                self.last_provider = "demo"
                return self._demo_response(role_hint, user_prompt)

        return self._demo_response(role_hint, user_prompt)

    @staticmethod
    def _extract_task_summary(prompt: str) -> str:
        """Extract the original user task from the prompt for Demo Mode."""
        match = re.search(r"(?:Original User Question / Task|User Task|Task):\s*(.+)", prompt, re.IGNORECASE)
        if match:
            return match.group(1).strip()[:200]
        for line in prompt.splitlines():
            clean = line.strip()
            if clean:
                return clean[:200]
        return "Requested AI system task"

    @staticmethod
    def _detect_domain(topic: str) -> str:
        lower = topic.lower()
        if any(k in lower for k in ("education", "student", "teacher", "school", "learning", "tutor", "grading", "classroom")):
            return "education"
        if any(k in lower for k in ("health", "medical", "hospital", "patient", "diagnosis", "clinical", "disease")):
            return "healthcare"
        if any(k in lower for k in ("attendance", "face recognition", "campus", "system", "design", "architecture", "software", "app")):
            return "system_design"
        return "general"

    def _demo_response(self, role_hint: str, user_prompt: str) -> str:
        """Produce rich, personalized responses in Demo Mode using profile & CareerKnowledgeBase."""
        if role_hint.startswith("career_"):
            return self._demo_career_response(role_hint, user_prompt)

        topic = self._extract_task_summary(user_prompt)
        domain = self._detect_domain(topic)

        if domain == "education":
            return self._demo_education(role_hint, topic)
        if domain == "healthcare":
            return self._demo_healthcare(role_hint, topic)
        if domain == "system_design":
            return self._demo_system_design(role_hint, topic)
        return self._demo_general(role_hint, topic)

    @staticmethod
    def _parse_profile_fields(prompt: str) -> dict[str, str]:
        fields: dict[str, str] = {}
        for key in (
            "Student Name",
            "Education Level",
            "Degree / Field of Study",
            "Current Skills & Proficiency",
            "Career Interests",
            "Target Career",
            "Available Learning Time",
            "Resource Preference",
        ):
            m = re.search(rf"{re.escape(key)}:\s*(.+)", prompt)
            if m:
                fields[key] = m.group(1).strip()
        return fields

    def _demo_career_response(self, role_hint: str, user_prompt: str) -> str:
        from knowledge_base import CareerKnowledgeBase

        kb = CareerKnowledgeBase()
        fields = self._parse_profile_fields(user_prompt)
        student_name = fields.get("Student Name", "Student")
        edu = fields.get("Education Level", "Undergraduate")
        degree = fields.get("Degree / Field of Study", "Computer Science")
        cur_skills_raw = fields.get("Current Skills & Proficiency", "Basic Programming (Beginner)")
        interests = fields.get("Career Interests", "Technology")
        target = fields.get("Target Career", "AI Engineer")
        time_raw = fields.get("Available Learning Time", "2.0 hours/day over 6 months (~312 total hours)")
        res_pref = fields.get("Resource Preference", "Free resources only")

        dur_match = re.search(r"(\d+)\s*months", time_raw)
        hrs_match = re.search(r"([\d.]+)\s*hours/day", time_raw)
        duration_months = int(dur_match.group(1)) if dur_match else 6
        hours_per_day = float(hrs_match.group(1)) if hrs_match else 2.0

        kb_career = kb.match_best_career(target, interests)
        career_title = kb_career["title"]
        req_tech = kb_career["required_technical_skills"]
        req_soft = kb_career["required_soft_skills"]
        seq = kb_career["beginner_learning_sequence"]
        projects = kb_career["suggested_practical_projects"]
        verified_res = kb_career["verified_learning_resources"]

        # Identify which required skills the student already has vs missing
        cur_lower = cur_skills_raw.lower()
        present_skills = [s for s in req_tech if any(tok in cur_lower for tok in s.lower().split() if len(tok) > 2)]
        missing_skills = [s for s in req_tech if s not in present_skills]

        if role_hint == "career_parent_plan":
            return json.dumps(
                {
                    "profile_assessment": (
                        f"Validated profile for {student_name} ({edu} in {degree}) targeting {career_title}. "
                        f"Existing foundation: {cur_skills_raw}. Time budget: {time_raw}."
                    ),
                    "child_1_subtask": (
                        f"Analyze {student_name}'s fit for {career_title}, suggest 2 alternative careers, "
                        f"and map required skills against existing skills ({cur_skills_raw})."
                    ),
                    "child_1_instructions": (
                        f"Respect resource preference ({res_pref}) and only cite verified Knowledge Base resources."
                    ),
                    "child_2_subtask": (
                        f"Perform skill gap analysis for missing skills ({', '.join(missing_skills[:4])}), "
                        f"design a realistic {duration_months}-month plan at {hours_per_day} hrs/day, "
                        "and review Child Agent 1's analysis."
                    ),
                    "child_2_instructions": (
                        "Flag any unrealistic pacing and recommend concrete portfolio projects."
                    ),
                },
                indent=2,
            )

        if role_hint == "career_child1_analysis":
            return (
                f"### Career & Skills Analysis for {student_name} (Child Agent 1)\n"
                f"- **Primary Career Recommendation:** {career_title} (aligns with {degree} and interests in {interests}).\n"
                f"- **Strengths Already Present:** {', '.join(present_skills) if present_skills else 'Foundational academic aptitude'}.\n"
                f"- **Key Technical Skills Needed:** {', '.join(req_tech)}.\n"
                f"- **Essential Soft Skills:** {', '.join(req_soft)}.\n"
                f"- **Resource Alignment ({res_pref}):** Prioritized {len(verified_res)} verified free resources "
                f"including {verified_res[0]['title']}."
            )

        if role_hint == "career_child1_share":
            return (
                f"Hi Child Agent 2, I analyzed {student_name}'s {degree} background for {career_title}. "
                f"They already have exposure to {', '.join(present_skills) if present_skills else 'introductory concepts'}, "
                f"while key gaps include {', '.join(missing_skills[:3])}. Please check if a {duration_months}-month "
                f"timeline at {hours_per_day} hrs/day is realistic and suggest priority projects."
            )

        if role_hint == "career_child2_review_plan":
            pace_note = (
                "Tight timeline — focus strictly on core fundamentals and 2 high-impact projects."
                if duration_months == 3 or hours_per_day < 1.5
                else "Balanced timeline — enough time for fundamentals, depth, and 3 portfolio projects."
            )
            return (
                "=== PEER FEEDBACK FOR CHILD AGENT 1 ===\n"
                f"Review for {student_name} ({career_title}):\n"
                f"- **Strengths:** Accurate skill mapping against {cur_skills_raw}.\n"
                f"- **Missing / Under-emphasized Areas:** Explicitly prioritize {missing_skills[0] if missing_skills else req_tech[0]} "
                f"and soft skills ({req_soft[0]}). {pace_note}\n\n"
                "=== ROADMAP PROPOSAL FOR PARENT AGENT ===\n"
                f"- **High-Priority Skill Gaps:** {', '.join(missing_skills[:3]) or req_tech[0]}\n"
                f"- **Learning Sequence ({duration_months} Months @ {hours_per_day} hrs/day):** {' -> '.join(seq)}\n"
                f"- **Recommended Projects:** {', '.join(p['title'] for p in projects)}"
            )

        if role_hint == "career_child1_improved":
            return (
                f"### Improved Career & Skills Report for {student_name} (Child Agent 1)\n"
                f"Incorporating Child Agent 2's feedback:\n"
                f"- **Prioritized Missing Skills:** Ordered {', '.join(missing_skills[:4] or req_tech[:4])} "
                f"to match {hours_per_day} hrs/day over {duration_months} months.\n"
                f"- **Integrated Soft Skills & Portfolio Focus:** Paired technical study with {req_soft[0]} "
                f"and hands-on project documentation."
            )

        if role_hint == "career_parent_guidance":
            return (
                f"Parent Career Coordinator Guidance: Both agents agree on {career_title} for {student_name}. "
                f"Ensure the final {duration_months}-month roadmap respects the {hours_per_day} hrs/day limit, "
                "uses only verified Knowledge Base URLs, and includes GitHub & CV preparation."
            )

        # career_parent_final -> return empty so ParentAgent._build_personalized_fallback builds exact validated JSON
        return "{}"

    @staticmethod
    def _demo_education(role_hint: str, topic: str) -> str:
        if role_hint == "parent_plan":
            return json.dumps(
                {
                    "task_analysis": (
                        f"The user wants a clear, comprehensive explanation of '{topic}'. "
                        "A complete answer must cover student-facing learning tools (personalized learning, "
                        "AI tutoring), educator support (automated grading, teacher assistance, performance "
                        "analytics), accessibility/inclusive education, and real-world challenges & ethical concerns."
                    ),
                    "child_1_subtask": (
                        "Research and explain core AI applications in learning & teaching: "
                        "personalized learning, AI tutoring systems, automated grading, and teacher assistance."
                    ),
                    "child_1_instructions": (
                        "Provide concrete explanations and classroom examples for each mechanism. "
                        "Focus on how students and teachers benefit day-to-day."
                    ),
                    "child_2_subtask": (
                        "Independently analyze student performance analytics, accessibility & inclusive education, "
                        "and challenges/ethical concerns (privacy, bias, over-reliance, equity). "
                        "Also review Child Agent 1's findings for any missing angles."
                    ),
                    "child_2_instructions": (
                        "Highlight measurable impact, inclusivity for diverse learners, and critical risks. "
                        "Provide direct feedback to Child Agent 1 on gaps to address."
                    ),
                },
                indent=2,
            )
        if role_hint == "child_1_execute":
            return (
                "### Core AI Capabilities in Education (Child Agent 1)\n"
                "1. **Personalized Learning:** Adaptive learning platforms analyze each student's pace, "
                "strengths, and knowledge gaps to dynamically adjust lesson difficulty, practice problems, "
                "and study paths.\n"
                "2. **AI Tutoring Systems:** Intelligent 24/7 tutors provide step-by-step hints, answer "
                "student questions in natural language, and reinforce concepts outside classroom hours.\n"
                "3. **Automated Grading:** AI evaluates objective quizzes, coding assignments, and even "
                "draft essays using rubric-aligned feedback, drastically reducing turnaround time.\n"
                "4. **Teacher Assistance:** AI helps educators generate lesson plans, quizzes, and "
                "differentiated reading materials, freeing up time for mentoring and creative instruction."
            )
        if role_hint == "child_1_question":
            return (
                "Hi Child Agent 2, I have documented how AI supports personalized learning, AI tutoring "
                "systems, automated grading, and teacher assistance. Could you review whether I missed "
                "critical dimensions such as data-driven student performance tracking, accessibility for "
                "students with disabilities, or ethical/privacy risks?"
            )
        if role_hint == "child_2_execute":
            return (
                "### Analytics, Inclusivity & Ethical Analysis (Child Agent 2)\n"
                "1. **Student Performance Analysis:** Predictive analytics identify at-risk students early "
                "by tracking attendance, assignment trends, and quiz mastery so teachers can intervene proactively.\n"
                "2. **Accessibility and Inclusive Education:** Speech-to-text, real-time captioning, "
                "text-to-speech, and multilingual translation empower students with visual, hearing, "
                "or language barriers to participate equally.\n"
                "3. **Challenges and Ethical Concerns:** Key risks include student data privacy, algorithmic "
                "bias in grading/predictions, academic dishonesty or over-reliance on AI, and the digital "
                "divide between well-funded and under-resourced schools."
            )
        if role_hint == "child_2_review":
            return (
                "Peer Review for Child Agent 1:\n"
                "- **Strengths:** Clear, practical coverage of personalized learning, AI tutors, automated "
                "grading, and teacher workload reduction.\n"
                "- **Missing Points Identified:** Your draft focuses on instructional tools but omits "
                "how institutions use **student performance analysis** for early intervention, how AI "
                "supports **accessibility and inclusive education**, and the **challenges & ethical concerns** "
                "(privacy, bias, and human oversight).\n"
                "- **Recommendation:** Explicitly connect automated grading and tutoring to human-in-the-loop "
                "teacher review and inclusive design."
            )
        if role_hint == "child_1_revise":
            return (
                "### Enriched Findings (Child Agent 1 — Revised)\n"
                "- **Personalized Learning & AI Tutoring Systems:** Adaptive pathways paired with 24/7 "
                "step-by-step tutoring, designed to supplement—not replace—human teachers.\n"
                "- **Automated Grading & Teacher Assistance:** Fast rubric-based grading with mandatory "
                "teacher oversight to prevent unfair scoring, plus automated lesson/quiz preparation.\n"
                "- **Integration with Analytics & Inclusivity:** Tutoring and grading signals feed into "
                "student performance dashboards and support multilingual/accessible learning formats."
            )
        if role_hint == "parent_guidance":
            return (
                "Parent Agent Guidance: Excellent collaboration. Child Agent 1 covered core instructional "
                "mechanisms well, and Child Agent 2 rightly flagged performance analytics, accessibility, "
                "and ethical safeguards. Ensure the final synthesis gives equal weight to all seven "
                "pillars and emphasizes responsible human-in-the-loop adoption."
            )
        if role_hint == "child_2_final":
            return (
                "### Final Analysis (Child Agent 2)\n"
                "- **Student Performance Analysis:** Early-warning dashboards help educators spot struggling "
                "learners before exams.\n"
                "- **Accessibility & Inclusive Education:** Live captions, screen-reader-friendly summaries, "
                "and instant translation break down learning barriers.\n"
                "- **Challenges & Ethical Concerns:** Institutions must enforce strict student data privacy, "
                "audit AI models for bias, prevent over-reliance, and ensure equitable access across all schools."
            )
        return (
            "## How Artificial Intelligence Can Improve Education\n\n"
            "Artificial Intelligence transforms education by tailoring instruction to individual learners, "
            "reducing repetitive administrative work for teachers, and making classrooms more inclusive—while "
            "requiring thoughtful governance.\n\n"
            "### 1. Personalized Learning\n"
            "AI platforms continuously assess a student's strengths, weaknesses, and learning pace. "
            "Instead of a one-size-fits-all curriculum, systems dynamically adapt difficulty levels, "
            "recommend targeted practice exercises, and reinforce concepts where a student struggles.\n\n"
            "### 2. AI Tutoring Systems\n"
            "Intelligent tutoring systems offer 24/7 interactive support outside class hours. They guide "
            "students step by step through problem-solving, answer follow-up questions in natural language, "
            "and provide immediate hints without judgment.\n\n"
            "### 3. Automated Grading\n"
            "AI speeds up evaluation for multiple-choice tests, coding exercises, and structured written "
            "responses. Beyond assigning scores, modern tools generate instant rubric-aligned feedback so "
            "students learn from mistakes right away.\n\n"
            "### 4. Teacher Assistance\n"
            "By automating routine tasks such as drafting quizzes, creating lesson outlines, summarizing "
            "materials, and organizing administrative records, AI frees teachers to focus on mentoring, "
            "critical-thinking discussions, and emotional support.\n\n"
            "### 5. Student Performance Analysis\n"
            "Predictive analytics aggregate quiz scores, engagement patterns, and assignment submissions to "
            "flag at-risk students early. Educators can intervene proactively with extra help before a "
            "student falls behind.\n\n"
            "### 6. Accessibility and Inclusive Education\n"
            "AI expands access for diverse learners through real-time speech-to-text captions for deaf or "
            "hard-of-hearing students, audio narration for visually impaired learners, dyslexia-friendly "
            "formatting, and instant multilingual translation for non-native speakers.\n\n"
            "### 7. Challenges and Ethical Concerns\n"
            "- **Data Privacy & Security:** Student records and behavioral data must be strictly protected.\n"
            "- **Algorithmic Bias:** Automated grading or risk predictions must be audited to avoid unfair outcomes.\n"
            "- **Over-Reliance & Academic Integrity:** Students may misuse generative AI if assignments are not "
            "designed around genuine understanding.\n"
            "- **Digital Divide:** Unequal access to devices and internet can widen educational gaps if not addressed.\n\n"
            "---\n"
            "**Parent Agent Review Note:** Verified against Child Agent 1's instructional research and "
            "Child Agent 2's analytics, inclusivity, and ethics review. All core dimensions are addressed."
        )

    @staticmethod
    def _demo_healthcare(role_hint: str, topic: str) -> str:
        if role_hint == "parent_plan":
            return json.dumps(
                {
                    "task_analysis": (
                        f"The user asks about '{topic}'. A thorough response must explain clinical "
                        "diagnostics (imaging, early detection, triage), personalized treatment & patient care, "
                        "operational efficiency, and critical safety/ethical safeguards."
                    ),
                    "child_1_subtask": "Explain AI in medical diagnostics, imaging analysis, early disease detection, and personalized treatment plans.",
                    "child_1_instructions": "Focus on concrete clinical mechanisms and benefits for doctors and patients.",
                    "child_2_subtask": "Analyze remote patient monitoring, hospital workflow optimization, and regulatory/ethical challenges (privacy, bias, clinical accountability).",
                    "child_2_instructions": "Provide independent analysis and review Child Agent 1's findings for missing safety/clinical points.",
                },
                indent=2,
            )
        if role_hint == "child_1_execute":
            return (
                "### Clinical Diagnostics & Treatment Support (Child Agent 1)\n"
                "1. **Medical Imaging & Radiology:** Computer vision models assist radiologists in detecting "
                "tumors, fractures, and retinal disease earlier and more consistently.\n"
                "2. **Early Disease Prediction:** Machine learning identifies subtle patterns in lab results "
                "and electronic health records (EHRs) to flag sepsis, diabetes, or cardiac risk early.\n"
                "3. **Personalized Treatment:** AI helps match oncology and chronic-care patients to "
                "targeted therapies based on genetics and clinical history."
            )
        if role_hint == "child_1_question":
            return (
                "Hi Child Agent 2, I covered AI in medical imaging, early risk prediction, and personalized "
                "treatment. What operational, patient-monitoring, or clinical safety/ethical points are missing?"
            )
        if role_hint == "child_2_execute":
            return (
                "### Patient Care, Operations & Ethics (Child Agent 2)\n"
                "1. **Remote Monitoring & Virtual Triage:** Wearables and symptom-triage assistants help "
                "monitor chronic patients at home and reduce unnecessary ER visits.\n"
                "2. **Clinician Workflow Relief:** AI medical scribes summarize consultations into EHR notes, "
                "reducing physician burnout.\n"
                "3. **Challenges & Ethics:** HIPAA/patient privacy, dataset bias across demographics, "
                "explainability of recommendations, and strict doctor-in-the-loop accountability."
            )
        if role_hint == "child_2_review":
            return (
                "Peer Review for Child Agent 1:\n"
                "- **Strengths:** Strong diagnostic and precision-medicine coverage.\n"
                "- **Missing Points:** Needs explicit coverage of clinician administrative relief (AI scribes), "
                "remote patient monitoring, and regulatory/bias risks where AI must remain decision-support rather than autonomous."
            )
        if role_hint == "child_1_revise":
            return (
                "### Enriched Clinical Findings (Child Agent 1 — Revised)\n"
                "- **Decision-Support Diagnostics:** Imaging and EHR risk models act as a second pair of eyes "
                "for clinicians, always requiring physician verification.\n"
                "- **Continuity of Care:** Integrates diagnostic alerts with remote monitoring and personalized care plans."
            )
        if role_hint == "parent_guidance":
            return (
                "Parent Agent Guidance: Both agents align well. Ensure the final answer clearly balances "
                "diagnostic breakthroughs, everyday patient/clinician benefits, and clinical safety/ethics."
            )
        if role_hint == "child_2_final":
            return (
                "### Final Care & Governance Analysis (Child Agent 2)\n"
                "- **Patient Experience:** Faster triage, continuous wearable monitoring, and less clinician paperwork.\n"
                "- **Safety & Governance:** Requires diverse training data, transparent explanations, and strict data privacy."
            )
        return (
            "## How AI Improves Healthcare Diagnostics and Patient Care\n\n"
            "### 1. Faster & More Accurate Diagnostics\n"
            "AI models analyze X-rays, MRIs, and pathology slides to highlight subtle anomalies, helping "
            "clinicians detect conditions like cancer or diabetic retinopathy earlier.\n\n"
            "### 2. Early Risk Prediction\n"
            "By examining longitudinal lab values and vitals in Electronic Health Records (EHRs), predictive "
            "models alert care teams to acute risks such as sepsis or heart failure hours before symptoms escalate.\n\n"
            "### 3. Personalized Treatment Plans\n"
            "AI synthesizes clinical guidelines, patient history, and genomic markers to help physicians "
            "tailor medication dosages and targeted therapies.\n\n"
            "### 4. Continuous Remote Monitoring & Triage\n"
            "Wearable sensors and virtual triage tools track chronic conditions at home, alerting doctors "
            "to abnormal trends and guiding patients to the right level of care.\n\n"
            "### 5. Reduced Clinician Burnout\n"
            "Ambient AI scribes draft structured clinical notes and referral letters, giving doctors and "
            "nurses more face-to-face time with patients.\n\n"
            "### 6. Challenges & Ethical Safeguards\n"
            "- **Patient Privacy:** Strict compliance with health data protection laws.\n"
            "- **Bias & Fairness:** Models must be validated across diverse age, gender, and ethnic groups.\n"
            "- **Human Oversight:** AI serves as clinical decision support; licensed clinicians remain accountable.\n\n"
            "---\n"
            "**Parent Agent Review Note:** Synthesized from Child Agent 1's diagnostic research and "
            "Child Agent 2's patient-care and clinical-governance review."
        )

    @staticmethod
    def _demo_system_design(role_hint: str, topic: str) -> str:
        if role_hint == "parent_plan":
            return json.dumps(
                {
                    "task_analysis": (
                        f"The user requested a practical design for '{topic}'. "
                        "This requires functional requirements, system workflow, data/security design, "
                        "reporting capabilities, and edge-case/privacy safeguards."
                    ),
                    "child_1_subtask": f"Design the core functional modules, user roles, and end-to-end workflow for: {topic}",
                    "child_1_instructions": "Specify concrete components, data flow, and reporting features tailored to this system.",
                    "child_2_subtask": f"Analyze accuracy edge cases, privacy/security compliance, database schema, and testing strategy for: {topic}",
                    "child_2_instructions": "Independently evaluate practical failure modes and review Child Agent 1's design for missing safeguards.",
                },
                indent=2,
            )
        if role_hint == "child_1_execute":
            return (
                f"### Core System Design (Child Agent 1)\n**System:** {topic}\n\n"
                "1. **Capture & Recognition Module:** Camera feed detects faces, aligns landmarks, and extracts "
                "encrypted facial embeddings (never raw photos) to match enrolled profiles.\n"
                "2. **Attendance Ledger & Schedule Binding:** Matches verified identities against active class/session "
                "timetables to prevent duplicate check-ins.\n"
                "3. **Automated Reporting Engine:** Generates daily/weekly CSV & PDF summaries for faculty and "
                "flags low-attendance thresholds automatically."
            )
        if role_hint == "child_1_question":
            return (
                "Hi Child Agent 2, I designed the recognition pipeline, timetable-bound attendance ledger, "
                "and automated reporting module. What edge cases (e.g., spoofing, lighting, consent/privacy) "
                "or validation steps should we add?"
            )
        if role_hint == "child_2_execute":
            return (
                f"### Reliability, Privacy & Validation Analysis (Child Agent 2)\n**System:** {topic}\n\n"
                "1. **Anti-Spoofing & Edge Cases:** Liveness detection prevents photo/video spoofing; manual "
                "faculty override handles poor lighting or occluded faces.\n"
                "2. **Privacy & Consent:** Store salted/encrypted vector embeddings with opt-in student consent "
                "and role-based access control (RBAC).\n"
                "3. **Testing Plan:** Precision/recall benchmarking across lighting conditions plus end-to-end "
                "report accuracy tests."
            )
        if role_hint == "child_2_review":
            return (
                "Peer Review for Child Agent 1:\n"
                "- **Strengths:** Clean separation between recognition, timetable binding, and automated reporting.\n"
                "- **Missing Points:** Needs explicit anti-spoofing (liveness check), a fallback manual check-in "
                "for false negatives, and student biometric data consent/retention rules."
            )
        if role_hint == "child_1_revise":
            return (
                "### Revised System Design (Child Agent 1)\n"
                "- Added **liveness detection** before embedding matching to block photo spoofing.\n"
                "- Added a **faculty manual-override fallback** for unrecognized students and defined "
                "automated retention/consent policies for stored embeddings."
            )
        if role_hint == "parent_guidance":
            return (
                "Parent Agent Guidance: Good alignment. Ensure the final design directly details the "
                "end-to-end system components, automated reporting outputs, anti-spoofing, and privacy controls."
            )
        if role_hint == "child_2_final":
            return (
                "### Final Verification & Security Deliverable (Child Agent 2)\n"
                "- Liveness + RBAC + encrypted embeddings ensure biometric compliance.\n"
                "- Benchmarked verification and manual fallback guarantee classroom reliability."
            )
        return (
            f"## Solution Design: {topic}\n\n"
            "### 1. System Overview\n"
            "A modular architecture combining real-time recognition, timetable-aware attendance logging, "
            "automated reporting, and strict biometric privacy controls.\n\n"
            "### 2. Core Functional Components\n"
            "- **Enrollment & Consent Portal:** Students register with explicit consent; only encrypted "
            "facial embeddings are stored.\n"
            "- **Liveness & Recognition Service:** Verifies live presence (anti-spoofing) and matches "
            "embeddings against the active course roster.\n"
            "- **Attendance & Override Ledger:** Logs timestamped attendance, prevents duplicates, and "
            "supports quick faculty manual override for edge cases.\n"
            "- **Automated Reporting Module:** Exports daily/semester attendance reports (CSV/PDF) and "
            "sends low-attendance alerts.\n\n"
            "### 3. Security, Privacy & Testing\n"
            "- Role-based access control (Admin, Faculty, Student) and encrypted storage.\n"
            "- Tested for lighting variation, occlusion fallback, and report accuracy.\n\n"
            "---\n"
            "**Parent Agent Review Note:** Verified both functional design (Child Agent 1) and "
            "anti-spoofing, privacy, and testing safeguards (Child Agent 2)."
        )

    @staticmethod
    def _demo_general(role_hint: str, topic: str) -> str:
        if role_hint == "parent_plan":
            return json.dumps(
                {
                    "task_analysis": (
                        f"Analyzed '{topic}' to identify its core concepts, practical applications, "
                        "real-world benefits, and limitations/challenges."
                    ),
                    "child_1_subtask": f"Explain the core concepts, mechanisms, and key benefits of: {topic}",
                    "child_1_instructions": "Directly answer the topic with clear explanations and concrete examples.",
                    "child_2_subtask": f"Independently analyze practical use cases, limitations, risks, and ethical/implementation challenges for: {topic}",
                    "child_2_instructions": "Provide independent critical analysis and review Child Agent 1's findings for missing points.",
                },
                indent=2,
            )
        if role_hint == "child_1_execute":
            return (
                f"### Core Concepts & Benefits (Child Agent 1)\n**Topic:** {topic}\n\n"
                "1. **Key Principles:** Explains the foundational mechanisms behind the topic in clear terms.\n"
                "2. **Primary Benefits:** Highlights efficiency gains, accuracy improvements, and scalability.\n"
                "3. **Practical Examples:** Connects each concept to real-world scenarios."
            )
        if role_hint == "child_1_question":
            return (
                f"Hi Child Agent 2, I have outlined the core concepts and primary benefits for '{topic}'. "
                "Could you check which practical edge cases, limitations, or real-world challenges are missing?"
            )
        if role_hint == "child_2_execute":
            return (
                f"### Critical Analysis & Challenges (Child Agent 2)\n**Topic:** {topic}\n\n"
                "1. **Real-World Applications:** Identifies where this delivers the highest practical value.\n"
                "2. **Limitations & Risks:** Highlights cost, reliability, bias, and adoption barriers.\n"
                "3. **Best Practices:** Recommends safeguards and human oversight."
            )
        if role_hint == "child_2_review":
            return (
                f"Peer Review for Child Agent 1 on '{topic}':\n"
                "- **Strengths:** Clear foundational explanation and well-structured benefits.\n"
                "- **Missing Points:** Needs stronger coverage of real-world limitations, ethical/risk factors, "
                "and concrete adoption challenges."
            )
        if role_hint == "child_1_revise":
            return (
                f"### Enriched Contribution (Child Agent 1 — Revised)\n"
                f"Updated explanation for '{topic}' integrating real-world constraints, balanced trade-offs, "
                "and concrete implementation context."
            )
        if role_hint == "parent_guidance":
            return (
                f"Parent Agent Guidance: Ensure the final answer directly addresses '{topic}' with "
                "clear benefits, real-world examples, and balanced discussion of challenges."
            )
        if role_hint == "child_2_final":
            return (
                f"### Final Critical Analysis (Child Agent 2)\n"
                f"Summarized practical impact, key risks, and actionable safeguards for '{topic}'."
            )
        return (
            f"## Comprehensive Answer: {topic}\n\n"
            f"### 1. Core Concepts & How It Works\n"
            f"A clear breakdown of the foundational mechanisms and goals behind **{topic}**.\n\n"
            f"### 2. Key Benefits & Practical Impact\n"
            f"- Improves efficiency, decision quality, and accessibility through structured automation and analysis.\n"
            f"- Delivers measurable real-world value when tailored to domain requirements.\n\n"
            f"### 3. Challenges, Limitations & Safeguards\n"
            f"- Requires careful attention to data quality, fairness, privacy, and human oversight.\n"
            f"- Successful adoption balances technical capability with clear governance.\n\n"
            "---\n"
            "**Parent Agent Review Note:** Combined Child Agent 1's core research with Child Agent 2's "
            "independent critical analysis."
        )


class BaseAgent:
    """Shared base class for Parent and Child agents."""

    def __init__(self, name: str, role: str, system_prompt: str, llm: LLMClient) -> None:
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.llm = llm
        self.status: str = AgentStatus.IDLE
        self.current_activity: str = "Waiting for task"
        self.last_output: str = ""

    def set_state(self, status: str, activity: str) -> None:
        self.status = status
        self.current_activity = activity

    def ask(self, user_prompt: str, role_hint: str, temperature: float = 0.5) -> str:
        output = self.llm.generate(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            role_hint=role_hint,
            temperature=temperature,
        )
        self.last_output = output
        return output
