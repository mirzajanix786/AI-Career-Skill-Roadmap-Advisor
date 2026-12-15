from __future__ import annotations

import os
from typing import Any, Dict, List

import streamlit as st

from agents import AgentMessage, AgentStatus, LLMClient, LLMError
from knowledge_base import CareerKnowledgeBase
from models import StudentProfile, validate_result_matches_profile
from orchestrator import CareerWorkflowResult, MultiAgentOrchestrator
from ui import (
    render_agent_collaboration,
    render_agent_status_cards,
    render_career_recommendations,
    render_header,
    render_learning_resources,
    render_personalized_roadmap,
    render_skill_gap_analysis,
    render_student_dashboard,
)

st.set_page_config(
    page_title="AI Career & Skill Roadmap Advisor",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_PAGES = [
    "Student Profile",
    "Student Dashboard",
    "Career Recommendations",
    "Skill Gap Analysis",
    "Agent Collaboration",
    "Personalized Roadmap",
    "Learning Resources",
]

EDUCATION_LEVELS = [
    "High School / Intermediate",
    "Undergraduate (BS/BSc)",
    "Graduate (MS/MSc)",
    "Bootcamp / Self-Taught",
    "Working Professional",
]

PROFICIENCY_LEVELS = ["Beginner", "Intermediate", "Advanced"]

RESOURCE_PREFERENCES = [
    "Free resources only",
    "Mostly free, open to affordable courses",
    "Paid & free resources",
]

CAREER_INTEREST_OPTIONS = [
    "Artificial Intelligence & LLMs",
    "Data & Analytics",
    "Software Engineering",
    "Web & Frontend Development",
    "Cybersecurity & Networking",
    "Cloud & DevOps",
    "UI/UX & Product Design",
]

EXAMPLE_PROFILES: Dict[str, Dict[str, Any]] = {
    "CS Undergrad -> AI Engineer (6 mo)": {
        "student_name": "Ayesha Khan",
        "education_level": "Undergraduate (BS/BSc)",
        "field_of_study": "Computer Science",
        "current_skills_text": "Python, HTML, Git",
        "default_proficiency": "Beginner",
        "career_interests": ["Artificial Intelligence & LLMs", "Software Engineering"],
        "target_career": "AI Engineer",
        "hours_per_day": 2.5,
        "duration_months": 6,
        "resource_preference": "Free resources only",
        "additional_goals": "Build 2 strong LLM projects for final year portfolio.",
    },
    "Business Grad -> Data Analyst (3 mo)": {
        "student_name": "Hamza Ali",
        "education_level": "Graduate (MS/MSc)",
        "field_of_study": "Business Administration",
        "current_skills_text": "Excel, Basic Statistics",
        "default_proficiency": "Intermediate",
        "career_interests": ["Data & Analytics"],
        "target_career": "Data Analyst",
        "hours_per_day": 2.0,
        "duration_months": 3,
        "resource_preference": "Free resources only",
        "additional_goals": "Prepare for junior data analyst interviews.",
    },
    "Self-Taught -> Cybersecurity Analyst (12 mo)": {
        "student_name": "Bilal Ahmed",
        "education_level": "Bootcamp / Self-Taught",
        "field_of_study": "Information Technology",
        "current_skills_text": "Networking Basics, Linux",
        "default_proficiency": "Beginner",
        "career_interests": ["Cybersecurity & Networking", "Cloud & DevOps"],
        "target_career": "Cybersecurity Analyst",
        "hours_per_day": 1.5,
        "duration_months": 12,
        "resource_preference": "Mostly free, open to affordable courses",
        "additional_goals": "Master OWASP Top 10 and log analysis.",
    },
}


def navigate_to(page_name: str) -> None:
    """Update active navigation target (top_nav_pills syncs at top of next rerun)."""
    st.session_state.active_nav = page_name


def on_top_nav_change() -> None:
    st.session_state.active_nav = st.session_state.top_nav_pills


def init_session_state() -> None:
    """Initialize Streamlit session state with clean empty defaults."""
    defaults: Dict[str, Any] = {
        "workflow_result": None,
        "connection_status": None,
        "active_nav": "Student Profile",
        "top_nav_pills": "Student Profile",
        "student_name": "",
        "education_level": EDUCATION_LEVELS[1],
        "field_of_study": "",
        "current_skills_text": "",
        "default_proficiency": "Beginner",
        "career_interests": [],
        "target_career": "AI Engineer",
        "hours_per_day": 2.0,
        "duration_months": 6,
        "resource_preference": RESOURCE_PREFERENCES[0],
        "additional_goals": "",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    # Always sync top_nav_pills before widgets are instantiated
    st.session_state.top_nav_pills = st.session_state.active_nav


def reset_profile_state() -> None:
    """Reset form fields and workflow results."""
    st.session_state.workflow_result = None
    navigate_to("Student Profile")
    st.session_state.student_name = ""
    st.session_state.education_level = EDUCATION_LEVELS[1]
    st.session_state.field_of_study = ""
    st.session_state.current_skills_text = ""
    st.session_state.default_proficiency = "Beginner"
    st.session_state.career_interests = []
    st.session_state.target_career = "AI Engineer"
    st.session_state.hours_per_day = 2.0
    st.session_state.duration_months = 6
    st.session_state.resource_preference = RESOURCE_PREFERENCES[0]
    st.session_state.additional_goals = ""


def default_snapshots() -> Dict[str, Dict[str, str]]:
    """Initial idle snapshots for the three agents."""
    return {
        "Parent Agent": {
            "role": "Career Coordinator (Supervisor)",
            "status": AgentStatus.IDLE,
            "activity": "Waiting for student profile",
            "last_output": "",
        },
        "Child Agent 1": {
            "role": "Career & Skills Analyst",
            "status": AgentStatus.IDLE,
            "activity": "Waiting for Parent Agent assignment",
            "last_output": "",
        },
        "Child Agent 2": {
            "role": "Career Planner & Reviewer",
            "status": AgentStatus.IDLE,
            "activity": "Waiting for Parent Agent assignment",
            "last_output": "",
        },
    }


init_session_state()
kb = CareerKnowledgeBase()
career_options = kb.list_careers()

# --- Sidebar: Application Navigation, AI Configuration, Utilities ---
with st.sidebar:
    st.markdown("### :material/school: Career Advisor")
    st.caption("Application Navigation")
    nav_icons = {
        "Student Profile": ":material/person:",
        "Student Dashboard": ":material/dashboard:",
        "Career Recommendations": ":material/work:",
        "Skill Gap Analysis": ":material/analytics:",
        "Agent Collaboration": ":material/diversity_3:",
        "Personalized Roadmap": ":material/map:",
        "Learning Resources": ":material/menu_book:",
    }
    for page_name in NAV_PAGES:
        is_active = st.session_state.active_nav == page_name
        if st.button(
            page_name,
            key=f"sidebar_nav_{page_name}",
            icon=nav_icons[page_name],
            type="primary" if is_active else "tertiary",
            width="stretch",
        ):
            navigate_to(page_name)
            st.rerun()

    st.divider()
    st.caption("AI Configuration")
    has_env_gemini = bool((os.getenv("GEMINI_API_KEY") or "").strip())
    default_mode = "Gemini (Live AI)" if has_env_gemini else "Demo Mode"

    mode_label = st.segmented_control(
        "Execution mode",
        ["Gemini (Live AI)", "Demo Mode", "OpenAI", "Auto"],
        default=default_mode,
        required=True,
        key="provider_mode_label",
    )

    mode_map = {
        "Gemini (Live AI)": "gemini",
        "Demo Mode": "demo",
        "OpenAI": "openai",
        "Auto": "auto",
    }
    selected_mode = mode_map[mode_label]

    gemini_model_name = st.text_input(
        "Gemini model",
        value=os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
        help="Configured via GEMINI_MODEL in .env.",
    )

    preview_client = LLMClient(mode=selected_mode, gemini_model=gemini_model_name)
    active_provider = preview_client.resolve_provider()

    if active_provider == "gemini":
        if preview_client._is_valid_key(preview_client.gemini_api_key):
            st.success(f"Gemini Live ({preview_client.gemini_model})", icon=":material/check_circle:")
        else:
            st.error("GEMINI_API_KEY missing in .env", icon=":material/error:")
    elif active_provider == "openai":
        if preview_client._is_valid_key(preview_client.openai_api_key):
            st.success(f"OpenAI Live ({preview_client.openai_model})", icon=":material/check_circle:")
        else:
            st.error("OPENAI_API_KEY missing in .env", icon=":material/error:")
    else:
        st.info("Demo Mode (Offline Knowledge Base)", icon=":material/science:")

    if st.button("Test Gemini Connection", icon=":material/bolt:", width="stretch"):
        test_client = LLMClient(mode="gemini", gemini_model=gemini_model_name)
        ok, msg = test_client.test_gemini_connection()
        st.session_state.connection_status = (ok, msg)

    if st.session_state.connection_status is not None:
        ok, msg = st.session_state.connection_status
        if ok:
            st.success(msg)
        else:
            st.error(msg)

    st.divider()
    st.caption("Utilities")
    if st.button("Reset Profile & Results", icon=":material/restart_alt:", width="stretch"):
        reset_profile_state()
        st.rerun()

# --- Main Content Area ---
result: CareerWorkflowResult | None = st.session_state.workflow_result
render_header(active_provider, gemini_model_name, result)

# Compact top pill navigation (synced with sidebar for mobile/tablet & quick switching)
st.segmented_control(
    "Navigation",
    NAV_PAGES,
    required=True,
    label_visibility="collapsed",
    key="top_nav_pills",
    on_change=on_top_nav_change,
)

cards_placeholder = st.empty()
progress_placeholder = st.empty()
error_placeholder = st.empty()

active_page = st.session_state.active_nav

if active_page == "Student Profile":
    with st.expander("Optional sample presets (for quick demo)", expanded=False):
        preset_cols = st.columns(len(EXAMPLE_PROFILES))
        for col, (label, data) in zip(preset_cols, EXAMPLE_PROFILES.items()):
            with col:
                if st.button(label, key=f"preset_{label}", width="stretch"):
                    st.session_state.workflow_result = None
                    for k, v in data.items():
                        st.session_state[k] = v
                    st.rerun()

    with st.form("student_profile_form"):
        col_left, col_right = st.columns(2, gap="medium")

        with col_left:
            st.markdown("#### A. Personal & Educational Information")
            student_name = st.text_input(
                "Student name (optional)",
                key="student_name",
                placeholder="e.g., Ayesha Khan",
            )
            education_level = st.selectbox("Education level *", EDUCATION_LEVELS, key="education_level")
            field_of_study = st.text_input(
                "Degree / field of study *",
                key="field_of_study",
                placeholder="e.g., Computer Science, Software Engineering",
            )

            st.markdown("#### C. Existing Skills")
            current_skills_text = st.text_input(
                "Current skills (comma-separated) *",
                key="current_skills_text",
                placeholder="e.g., Python, SQL, HTML, Git",
            )
            default_proficiency = st.segmented_control(
                "Overall skill proficiency level *",
                PROFICIENCY_LEVELS,
                key="default_proficiency",
                required=True,
            )

        with col_right:
            st.markdown("#### B. Career Preferences")
            career_interests = st.multiselect(
                "Career interests *",
                CAREER_INTEREST_OPTIONS,
                key="career_interests",
            )
            target_career = st.selectbox("Target career *", career_options, key="target_career")

            st.markdown("#### D. Learning Availability")
            avail_c1, avail_c2 = st.columns(2)
            with avail_c1:
                hours_per_day = st.number_input(
                    "Hours per day *",
                    min_value=0.5,
                    max_value=16.0,
                    step=0.5,
                    key="hours_per_day",
                )
            with avail_c2:
                duration_months = st.segmented_control(
                    "Duration (months) *",
                    [3, 6, 12],
                    key="duration_months",
                    required=True,
                )
            resource_preference = st.selectbox(
                "Budget / resource preference *",
                RESOURCE_PREFERENCES,
                key="resource_preference",
            )

        st.markdown("#### E. Additional Goals")
        additional_goals = st.text_area(
            "Additional goals (optional)",
            key="additional_goals",
            height=68,
            placeholder="e.g., internship preparation, portfolio projects, interview readiness...",
        )

        submitted = st.form_submit_button(
            "Generate My Career Roadmap",
            type="primary",
            icon=":material/rocket_launch:",
            width="stretch",
        )

    if submitted:
        st.session_state.workflow_result = None
        result = None

        skills_list = [s.strip() for s in current_skills_text.split(",") if s.strip()]
        proficiency_map = {s: default_proficiency for s in skills_list}
        profile = StudentProfile(
            student_name=student_name,
            education_level=education_level,
            field_of_study=field_of_study,
            current_skills=skills_list,
            skill_proficiency=proficiency_map,
            career_interests=career_interests,
            target_career=target_career,
            hours_per_day=float(hours_per_day),
            duration_months=int(duration_months),
            resource_preference=resource_preference,
            additional_goals=additional_goals,
        )

        validation_errors = profile.validate()
        if validation_errors:
            with cards_placeholder.container():
                render_agent_status_cards(default_snapshots())
            error_placeholder.error("\n".join(f"- {err}" for err in validation_errors), title="Incomplete Profile")
        else:
            llm_client = LLMClient(mode=selected_mode, gemini_model=gemini_model_name)
            orchestrator = MultiAgentOrchestrator(llm_client=llm_client, kb=kb)

            def on_stage_update(
                stage_label: str,
                snapshots: Dict[str, Dict[str, str]],
                _msgs: List[AgentMessage],
            ) -> None:
                with cards_placeholder.container():
                    render_agent_status_cards(snapshots)
                if stage_label:
                    progress_placeholder.info(f"Running: **{stage_label}**", icon=":material/autorenew:")

            try:
                error_placeholder.empty()
                new_result = orchestrator.run(profile, on_update=on_stage_update)
                mismatches = validate_result_matches_profile(new_result.final_roadmap, profile)
                if mismatches:
                    raise ValueError("Generated result mismatch: " + "; ".join(mismatches))
                st.session_state.workflow_result = new_result
                navigate_to("Student Dashboard")
                progress_placeholder.empty()
                st.rerun()
            except LLMError as exc:
                st.session_state.workflow_result = None
                progress_placeholder.empty()
                snaps = orchestrator.get_agent_snapshots()
                for s in snaps.values():
                    if s["status"] != AgentStatus.COMPLETED:
                        s["status"] = AgentStatus.ERROR
                with cards_placeholder.container():
                    render_agent_status_cards(snaps)
                error_placeholder.error(str(exc), title="Live AI Provider Error")
            except Exception as exc:
                st.session_state.workflow_result = None
                progress_placeholder.empty()
                error_placeholder.error(f"Unexpected error: {exc}", title="Workflow Error")

elif active_page == "Student Dashboard":
    if result is not None:
        if result.fallback_notice:
            st.warning(result.fallback_notice, title="Provider Notice")
        render_agent_status_cards(result.agent_snapshots)
    render_student_dashboard(result)

elif active_page == "Career Recommendations":
    render_career_recommendations(result)

elif active_page == "Skill Gap Analysis":
    render_skill_gap_analysis(result)

elif active_page == "Agent Collaboration":
    render_agent_status_cards(result.agent_snapshots if result else default_snapshots())
    render_agent_collaboration(result)

elif active_page == "Personalized Roadmap":
    render_personalized_roadmap(result)

elif active_page == "Learning Resources":
    render_learning_resources(result)
