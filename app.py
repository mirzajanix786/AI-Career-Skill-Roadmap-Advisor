from __future__ import annotations

import os
from typing import Any, Dict, List

import streamlit as st

from agents import AgentMessage, AgentStatus, LLMClient, LLMError
from knowledge_base import CareerKnowledgeBase
from models import StudentProfile, validate_result_matches_profile
from orchestrator import CareerWorkflowResult, MultiAgentOrchestrator
from ui import (
    inject_light_premium_styles,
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

inject_light_premium_styles()

NAV_PAGES = [
    "Student Profile",
    "Student Dashboard",
    "Career Recommendations",
    "Skill Gap Analysis",
    "Agent Collaboration",
    "Personalized Roadmap",
    "Learning Resources",
]

COMPACT_NAV_LABELS: Dict[str, str] = {
    "Student Profile": "Profile",
    "Student Dashboard": "Dashboard",
    "Career Recommendations": "Careers",
    "Skill Gap Analysis": "Skill Gaps",
    "Agent Collaboration": "Agents",
    "Personalized Roadmap": "Roadmap",
    "Learning Resources": "Resources",
}

EDUCATION_LEVELS = [
    "Middle School",
    "High School / Intermediate",
    "Diploma",
    "Associate Degree",
    "Undergraduate (BS/BSc)",
    "Graduate (MS/MSc)",
    "Postgraduate Diploma",
    "Doctorate (PhD)",
    "Professional Certification",
    "Self-Taught",
    "Currently Studying",
    "Other",
]

PROFICIENCY_LEVELS = [
    "Beginner",
    "Intermediate",
    "Advanced",
    "Expert",
    "Not Sure / Need Assessment",
    "Other",
]

RESOURCE_PREFERENCES = [
    "Free Resources Only",
    "Mostly Free, Affordable Paid Courses",
    "Balanced Free and Paid Resources",
    "Premium Paid Courses",
    "University-Level Learning",
    "Employer-Sponsored Learning",
    "Scholarship-Based Learning",
    "No Budget Limitation",
    "Other",
]

CAREER_INTEREST_OPTIONS = [
    "Artificial Intelligence & LLMs",
    "Web & Frontend Development",
    "Backend Development",
    "Full Stack Development",
    "Data & Analytics",
    "Software Engineering",
    "Cybersecurity",
    "Cloud Computing",
    "DevOps",
    "Mobile App Development",
    "UI/UX Design",
    "Game Development",
    "Blockchain",
    "Robotics",
    "Embedded Systems",
    "Business & Entrepreneurship",
    "Digital Marketing",
    "Finance & Accounting",
    "Healthcare & Biotechnology",
    "Research & Academia",
]

SKILL_SUGGESTIONS = [
    # Programming
    "Python", "JavaScript", "TypeScript", "Java", "C++", "PHP", "C#",
    # Web Development
    "HTML", "CSS", "React", "Next.js", "Node.js", "Tailwind CSS", "REST APIs",
    # AI & Data
    "Artificial Intelligence", "Machine Learning", "Deep Learning", "SQL",
    "Pandas", "NumPy", "PyTorch", "TensorFlow", "Prompt Engineering", "Statistics",
    # Design
    "Figma", "Adobe Photoshop", "Illustrator", "UI/UX Design",
    # Business
    "Communication", "Leadership", "Project Management", "Sales", "Marketing", "Business Analysis",
    # Other
    "Research", "Writing", "Teaching", "Problem Solving", "Critical Thinking",
    "Networking Basics", "Linux", "Git", "Excel", "Web Development",
]

TARGET_CAREER_OPTIONS = [
    # Technology
    "AI Engineer",
    "Machine Learning Engineer",
    "Data Scientist",
    "Data Analyst",
    "Software Engineer",
    "Full Stack Developer",
    "Frontend Developer",
    "Backend Developer",
    "DevOps Engineer",
    "Cloud Engineer",
    "Cybersecurity Analyst",
    "Mobile App Developer",
    "Robotics Engineer",
    "NLP Engineer",
    "Computer Vision Engineer",
    "AI Automation Specialist",
    # Business
    "Business Analyst",
    "Product Manager",
    "Project Manager",
    "Digital Marketing Specialist",
    "Financial Analyst",
    "Business Consultant",
    "Entrepreneur",
    # Other industries
    "Healthcare Professional",
    "Research Scientist",
    "Teacher / Educator",
    "Graphic Designer",
    "UI/UX Designer",
    "Architect",
    "Civil Engineer",
    "Mechanical Engineer",
    "Lawyer",
    "Journalist",
    "Content Creator",
    # Custom
    "Other / Enter Your Own Career",
]

EXAMPLE_PROFILES: Dict[str, Dict[str, Any]] = {
    "CS Undergrad -> AI Engineer (6 mo)": {
        "student_name": "Ayesha Khan",
        "education_level": "Undergraduate (BS/BSc)",
        "field_of_study": "Computer Science",
        "selected_skills": ["Python", "HTML", "Git"],
        "default_proficiency": "Beginner",
        "career_interests": ["Artificial Intelligence & LLMs", "Software Engineering"],
        "target_career_choice": "AI Engineer",
        "hours_per_day": 2.5,
        "duration_choice": 6,
        "resource_preference": "Free Resources Only",
        "additional_goals": "Build 2 strong LLM projects for final year portfolio.",
    },
    "Business Grad -> Data Analyst (3 mo)": {
        "student_name": "Hamza Ali",
        "education_level": "Graduate (MS/MSc)",
        "field_of_study": "Business Administration",
        "selected_skills": ["Excel", "Statistics"],
        "default_proficiency": "Intermediate",
        "career_interests": ["Data & Analytics"],
        "target_career_choice": "Data Analyst",
        "hours_per_day": 2.0,
        "duration_choice": 3,
        "resource_preference": "Free Resources Only",
        "additional_goals": "Prepare for junior data analyst interviews.",
    },
    "Self-Taught -> Cybersecurity Analyst (12 mo)": {
        "student_name": "Bilal Ahmed",
        "education_level": "Self-Taught",
        "field_of_study": "Information Technology",
        "selected_skills": ["Networking Basics", "Linux"],
        "default_proficiency": "Beginner",
        "career_interests": ["Cybersecurity", "Cloud Computing"],
        "target_career_choice": "Cybersecurity Analyst",
        "hours_per_day": 1.5,
        "duration_choice": 12,
        "resource_preference": "Mostly Free, Affordable Paid Courses",
        "additional_goals": "Master OWASP Top 10 and log analysis.",
    },
}


def navigate_to(page_name: str) -> None:
    """Update active navigation target (top_nav_pills syncs at top of next rerun)."""
    st.session_state.active_nav = page_name


def on_top_nav_change() -> None:
    st.session_state.active_nav = st.session_state.top_nav_pills


def add_custom_skill_callback() -> None:
    clean_sk = st.session_state.new_custom_skill.strip()
    if clean_sk:
        if clean_sk not in st.session_state.custom_skill_options:
            st.session_state.custom_skill_options.append(clean_sk)
        if clean_sk not in st.session_state.selected_skills:
            st.session_state.selected_skills = list(st.session_state.selected_skills) + [clean_sk]
    st.session_state.new_custom_skill = ""


def add_custom_interest_callback() -> None:
    clean_int = st.session_state.new_custom_interest.strip()
    if clean_int:
        if clean_int not in st.session_state.custom_interest_options:
            st.session_state.custom_interest_options.append(clean_int)
        if clean_int not in st.session_state.career_interests:
            st.session_state.career_interests = list(st.session_state.career_interests) + [clean_int]
    st.session_state.new_custom_interest = ""


def init_session_state() -> None:
    """Initialize Streamlit session state with clean empty defaults."""
    defaults: Dict[str, Any] = {
        "workflow_result": None,
        "connection_status": None,
        "active_nav": "Student Profile",
        "top_nav_pills": "Student Profile",
        "student_name": "",
        "education_level": "Undergraduate (BS/BSc)",
        "custom_education_level": "",
        "field_of_study": "",
        "selected_skills": [],
        "custom_skill_options": list(SKILL_SUGGESTIONS),
        "new_custom_skill": "",
        "default_proficiency": "Beginner",
        "custom_proficiency": "",
        "career_interests": [],
        "custom_interest_options": list(CAREER_INTEREST_OPTIONS),
        "new_custom_interest": "",
        "target_career_choice": "AI Engineer",
        "custom_target_career": "",
        "hours_per_day": 2.0,
        "duration_choice": 6,
        "custom_duration_months": 9,
        "resource_preference": RESOURCE_PREFERENCES[0],
        "custom_resource_preference": "",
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
    st.session_state.education_level = "Undergraduate (BS/BSc)"
    st.session_state.custom_education_level = ""
    st.session_state.field_of_study = ""
    st.session_state.selected_skills = []
    st.session_state.new_custom_skill = ""
    st.session_state.default_proficiency = "Beginner"
    st.session_state.custom_proficiency = ""
    st.session_state.career_interests = []
    st.session_state.new_custom_interest = ""
    st.session_state.target_career_choice = "AI Engineer"
    st.session_state.custom_target_career = ""
    st.session_state.hours_per_day = 2.0
    st.session_state.duration_choice = 6
    st.session_state.custom_duration_months = 9
    st.session_state.resource_preference = RESOURCE_PREFERENCES[0]
    st.session_state.custom_resource_preference = ""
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

# Compact top pill navigation (single-line at 1366x768 @ 100% zoom, synced with sidebar)
st.segmented_control(
    "Navigation",
    NAV_PAGES,
    format_func=lambda p: COMPACT_NAV_LABELS.get(p, p),
    required=True,
    label_visibility="collapsed",
    key="top_nav_pills",
    on_change=on_top_nav_change,
    width="stretch",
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

    with st.container(border=True):
        col_left, col_right = st.columns(2, gap="medium")

        with col_left:
            st.markdown("#### A. Personal & Educational Information")
            student_name = st.text_input(
                "Student name (optional)",
                key="student_name",
                placeholder="e.g., Ayesha Khan",
            )
            education_choice = st.selectbox("Education level *", EDUCATION_LEVELS, key="education_level")
            custom_edu = ""
            if education_choice == "Other":
                custom_edu = st.text_input(
                    "Enter your education level *",
                    key="custom_education_level",
                    placeholder="e.g., Environmental Sciences Diploma, Bootcamp Graduate",
                )
            field_of_study = st.text_input(
                "Degree / field of study *",
                key="field_of_study",
                placeholder="e.g., Computer Science, Business Administration, Economics, Medical Sciences",
            )

            st.markdown("#### C. Existing Skills")
            selected_skills = st.multiselect(
                "Select or search skills (technical & non-technical) *",
                options=st.session_state.custom_skill_options,
                key="selected_skills",
                placeholder="Search Python, React, Sales, Research, or add custom below...",
            )
            sk_c1, sk_c2 = st.columns([3, 1], vertical_alignment="bottom")
            with sk_c1:
                new_skill = st.text_input(
                    "Add custom skill",
                    key="new_custom_skill",
                    placeholder="e.g., LangChain, GIS, Clinical Trials",
                    label_visibility="collapsed",
                )
            with sk_c2:
                st.button(
                    "+ Add Skill",
                    key="add_custom_skill_btn",
                    width="stretch",
                    on_click=add_custom_skill_callback,
                )

            prof_choice = st.selectbox(
                "Overall skill proficiency level *",
                PROFICIENCY_LEVELS,
                key="default_proficiency",
            )
            custom_prof = ""
            if prof_choice == "Other":
                custom_prof = st.text_input(
                    "Describe your proficiency *",
                    key="custom_proficiency",
                    placeholder="e.g., Strong in theory, beginner in coding",
                )

        with col_right:
            st.markdown("#### B. Career Preferences")
            career_interests = st.multiselect(
                "Career interests (search or add custom) *",
                options=st.session_state.custom_interest_options,
                key="career_interests",
                placeholder="Search interests or add custom below...",
            )
            int_c1, int_c2 = st.columns([3, 1], vertical_alignment="bottom")
            with int_c1:
                new_interest = st.text_input(
                    "Add custom interest",
                    key="new_custom_interest",
                    placeholder="e.g., AI Automation for Healthcare, Climate Technology",
                    label_visibility="collapsed",
                )
            with int_c2:
                st.button(
                    "+ Add Custom Interest",
                    key="add_custom_interest_btn",
                    width="stretch",
                    on_click=add_custom_interest_callback,
                )

            target_choice = st.selectbox(
                "Target career (search or choose Other) *",
                TARGET_CAREER_OPTIONS,
                key="target_career_choice",
            )
            custom_career = ""
            if target_choice == "Other / Enter Your Own Career":
                custom_career = st.text_input(
                    "Enter your custom target career *",
                    key="custom_target_career",
                    placeholder="e.g., AI Healthcare Consultant, Climate Data Scientist",
                )

            st.markdown("#### D. Learning Availability & Budget")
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
                duration_choice = st.segmented_control(
                    "Duration (months) *",
                    [3, 6, 12, "Custom"],
                    key="duration_choice",
                    required=True,
                )
            if duration_choice == "Custom":
                duration_months = int(
                    st.number_input(
                        "Enter your preferred duration in months *",
                        min_value=1,
                        max_value=36,
                        step=1,
                        key="custom_duration_months",
                    )
                )
            else:
                duration_months = int(duration_choice)

            budget_choice = st.selectbox(
                "Budget / resource preference *",
                RESOURCE_PREFERENCES,
                key="resource_preference",
            )
            custom_budget = ""
            if budget_choice == "Other":
                custom_budget = st.text_input(
                    "Describe your budget or resource preference *",
                    key="custom_resource_preference",
                    placeholder="e.g., Free videos + local university library",
                )

        st.markdown("#### E. Additional Goals")
        additional_goals = st.text_area(
            "Additional goals (optional)",
            key="additional_goals",
            height=68,
            placeholder="e.g., Internship preparation, Freelancing, Remote job preparation, Portfolio development, Career change...",
        )

        submitted = st.button(
            "Generate My Career Roadmap",
            type="primary",
            icon=":material/rocket_launch:",
            width="stretch",
            key="generate_roadmap_btn",
        )

    if submitted:
        st.session_state.workflow_result = None
        result = None

        final_education = custom_edu.strip() if education_choice == "Other" else education_choice
        final_target = custom_career.strip() if target_choice == "Other / Enter Your Own Career" else target_choice
        final_prof = custom_prof.strip() if prof_choice == "Other" else prof_choice
        final_budget = custom_budget.strip() if budget_choice == "Other" else budget_choice

        # Deduplicate skills cleanly
        skills_list = list(dict.fromkeys(s.strip() for s in selected_skills if s.strip()))
        proficiency_map = {s: final_prof for s in skills_list}
        interests_list = list(dict.fromkeys(i.strip() for i in career_interests if i.strip()))

        profile = StudentProfile(
            student_name=student_name,
            education_level=final_education,
            field_of_study=field_of_study,
            current_skills=skills_list,
            skill_proficiency=proficiency_map,
            career_interests=interests_list,
            target_career=final_target,
            hours_per_day=float(hours_per_day),
            duration_months=int(duration_months),
            resource_preference=final_budget,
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
