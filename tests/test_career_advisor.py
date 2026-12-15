import os
import pytest

from agents import AgentStatus, ChildAgent1, ChildAgent2, LLMClient, LLMError, ParentAgent
from models import StudentProfile, validate_final_roadmap, validate_result_matches_profile
from orchestrator import MultiAgentOrchestrator
from utils import generate_roadmap_pdf


def make_ai_engineer_profile() -> StudentProfile:
    return StudentProfile(
        student_name="Ayesha Khan",
        education_level="Undergraduate (BS/BSc)",
        field_of_study="Computer Science",
        current_skills=["Python", "HTML", "Git"],
        skill_proficiency={"Python": "Beginner", "HTML": "Intermediate", "Git": "Beginner"},
        career_interests=["Artificial Intelligence & LLMs", "Software Engineering"],
        target_career="AI Engineer",
        hours_per_day=2.5,
        duration_months=6,
        resource_preference="Free resources only",
        additional_goals="Build 2 strong LLM projects for final year portfolio.",
    )


def make_data_analyst_profile() -> StudentProfile:
    return StudentProfile(
        student_name="Hamza Ali",
        education_level="Graduate (MS/MSc)",
        field_of_study="Business Administration",
        current_skills=["Excel", "Basic Statistics"],
        skill_proficiency={"Excel": "Intermediate", "Basic Statistics": "Beginner"},
        career_interests=["Data & Analytics"],
        target_career="Data Analyst",
        hours_per_day=2.0,
        duration_months=3,
        resource_preference="Free resources only",
        additional_goals="Prepare for junior data analyst interviews.",
    )


def test_exactly_three_agents_instantiated() -> None:
    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    snapshots = orch.get_agent_snapshots()
    assert len(snapshots) == 3
    assert isinstance(orch.parent, ParentAgent)
    assert isinstance(orch.child1, ChildAgent1)
    assert isinstance(orch.child2, ChildAgent2)


def test_full_collaboration_and_13_section_roadmap() -> None:
    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    profile = make_ai_engineer_profile()
    result = orch.run(profile)

    # All 3 agents completed
    for snap in result.agent_snapshots.values():
        assert snap["status"] == AgentStatus.COMPLETED

    # Parent delegated both tasks
    instructions = [m for m in result.messages if m.sender == "Parent Agent" and m.message_type == "INSTRUCTION"]
    assert len(instructions) == 2

    # Child 1 generated career analysis and shared with Child 2
    assert any(m.sender == "Child Agent 1" and m.message_type == "CAREER_ANALYSIS" for m in result.messages)
    c1_to_c2 = [m for m in result.messages if m.sender == "Child Agent 1" and m.receiver == "Child Agent 2"]
    assert len(c1_to_c2) == 1
    assert "AI Engineer" in c1_to_c2[0].content

    # Child 2 sent peer feedback and roadmap proposal
    c2_to_c1 = [m for m in result.messages if m.sender == "Child Agent 2" and m.receiver == "Child Agent 1"]
    assert len(c2_to_c1) == 1
    assert "Ayesha Khan" in c2_to_c1[0].content
    assert any(m.sender == "Child Agent 2" and m.message_type == "ROADMAP_PROPOSAL" for m in result.messages)

    # Child 1 responded to peer feedback
    assert any(m.sender == "Child Agent 1" and m.message_type == "IMPROVED_ANALYSIS" for m in result.messages)

    # Parent synthesized and validated all 13 sections
    assert validate_final_roadmap(result.final_roadmap) == []
    assert result.final_roadmap["recommended_career"] == "AI Engineer"
    assert len(result.final_roadmap["month_wise_roadmap"]) == 6


def test_different_profiles_produce_meaningfully_different_roadmaps() -> None:
    orch1 = MultiAgentOrchestrator(LLMClient(mode="demo"))
    res1 = orch1.run(make_ai_engineer_profile())

    orch2 = MultiAgentOrchestrator(LLMClient(mode="demo"))
    res2 = orch2.run(make_data_analyst_profile())

    assert res1.final_roadmap["recommended_career"] != res2.final_roadmap["recommended_career"]
    assert len(res1.final_roadmap["month_wise_roadmap"]) == 6
    assert len(res2.final_roadmap["month_wise_roadmap"]) == 3
    assert res1.final_roadmap["practical_projects"] != res2.final_roadmap["practical_projects"]


def test_invalid_or_incomplete_profile_handled() -> None:
    bad_profile = StudentProfile(
        student_name="",
        education_level="",
        field_of_study="",
        current_skills=[],
        career_interests=[],
        target_career="",
        hours_per_day=0,
        duration_months=5,
    )
    errors = bad_profile.validate()
    assert len(errors) >= 5

    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    with pytest.raises(ValueError, match="Invalid student profile"):
        orch.run(bad_profile)


def test_pdf_export_works() -> None:
    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    profile = make_ai_engineer_profile()
    result = orch.run(profile)
    pdf_bytes = generate_roadmap_pdf(result.final_roadmap, profile)
    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000


def test_demo_mode_without_api_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    client = LLMClient(mode="auto", openai_api_key="", gemini_api_key="")
    assert client.resolve_provider() == "demo"


def test_strict_gemini_mode_never_silently_switches_to_demo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "")
    client = LLMClient(mode="gemini", gemini_api_key="")
    assert client.resolve_provider() == "gemini"
    with pytest.raises(LLMError, match="GEMINI_API_KEY is missing"):
        client.generate("sys", "user", role_hint="career_child1_analysis")


def test_profile_mismatch_validation() -> None:
    bilal = StudentProfile(
        student_name="Bilal Ahmed",
        education_level="Bootcamp / Self-Taught",
        field_of_study="Information Technology",
        current_skills=["Networking Basics", "Linux"],
        career_interests=["Cybersecurity & Networking"],
        target_career="Cybersecurity Analyst",
        hours_per_day=1.5,
        duration_months=12,
    )
    stale_roadmap = {
        "student_profile_summary": "Ayesha Khan (Undergraduate in Computer Science) targeting AI Engineer.",
        "recommended_career": "AI Engineer",
    }
    mismatches = validate_result_matches_profile(stale_roadmap, bilal)
    assert len(mismatches) == 2


def test_streamlit_7_tabs_and_consecutive_profiles_no_stale_state() -> None:
    from streamlit.testing.v1 import AppTest

    app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    assert not at.exception
    assert len(at.segmented_control(key="top_nav_pills").options) == 7

    at.sidebar.segmented_control[0].set_value("Demo Mode").run()

    # --- Submission 1: Ayesha Khan -> AI Engineer ---
    at.text_input(key="student_name").set_value("Ayesha Khan").run()
    at.text_input(key="field_of_study").set_value("Computer Science").run()
    at.multiselect(key="selected_skills").set_value(["Python", "HTML", "Git"]).run()
    at.multiselect(key="career_interests").set_value(["Artificial Intelligence & LLMs"]).run()
    at.selectbox(key="target_career_choice").set_value("AI Engineer").run()
    at.number_input(key="hours_per_day").set_value(2.5).run()
    at.segmented_control(key="duration_choice").set_value(6).run()

    submit_btn = [b for b in at.button if "Generate My Career Roadmap" in b.label][0]
    submit_btn.click().run()
    assert not at.exception

    res1 = at.session_state["workflow_result"]
    assert res1 is not None
    assert res1.profile.student_name == "Ayesha Khan"
    assert res1.final_roadmap["recommended_career"] == "AI Engineer"
    assert len(res1.final_roadmap["month_wise_roadmap"]) == 6
    run_id_1 = res1.run_id

    # Navigate back to Student Profile for Submission 2 (same Streamlit session, no restart)
    at.segmented_control(key="top_nav_pills").set_value("Student Profile").run()
    assert not at.exception

    # --- Submission 2: Bilal Ahmed -> Cybersecurity Analyst ---
    at.text_input(key="student_name").set_value("Bilal Ahmed").run()
    at.selectbox(key="education_level").set_value("Self-Taught").run()
    at.text_input(key="field_of_study").set_value("Information Technology").run()
    at.multiselect(key="selected_skills").set_value(["Networking Basics", "Linux"]).run()
    at.multiselect(key="career_interests").set_value(["Cybersecurity"]).run()
    at.selectbox(key="target_career_choice").set_value("Cybersecurity Analyst").run()
    at.number_input(key="hours_per_day").set_value(1.5).run()
    at.segmented_control(key="duration_choice").set_value(12).run()

    submit_btn = [b for b in at.button if "Generate My Career Roadmap" in b.label][0]
    submit_btn.click().run()
    assert not at.exception

    res2 = at.session_state["workflow_result"]
    assert res2 is not None
    assert res2.run_id != run_id_1
    assert res2.profile.student_name == "Bilal Ahmed"
    assert res2.final_roadmap["recommended_career"] == "Cybersecurity Analyst"
    assert "Bilal Ahmed" in res2.final_roadmap["student_profile_summary"]
    assert "Ayesha Khan" not in res2.final_roadmap["student_profile_summary"]
    assert len(res2.final_roadmap["month_wise_roadmap"]) == 12

    # Navigate across all remaining sections and verify zero exceptions
    for page in (
        "Student Dashboard",
        "Career Recommendations",
        "Skill Gap Analysis",
        "Agent Collaboration",
        "Personalized Roadmap",
        "Learning Resources",
    ):
        at.segmented_control(key="top_nav_pills").set_value(page).run()
        assert not at.exception, f"Page '{page}' raised exception: {at.exception}"


def test_broad_skill_artificial_intelligence_recognition() -> None:
    profile = StudentProfile(
        student_name="Test Broad AI",
        education_level="Undergraduate (BS/BSc)",
        field_of_study="Computer Science",
        current_skills=["Artificial Intelligence"],
        skill_proficiency={"Artificial Intelligence": "Beginner"},
        career_interests=["Artificial Intelligence & LLMs"],
        target_career="AI Engineer",
        hours_per_day=2.0,
        duration_months=6,
    )
    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    res = orch.run(profile)
    gaps = {g["skill"]: g for g in res.final_roadmap["skill_gap_analysis"]}

    # Broad AI gives foundational exposure to conceptual ML/LLM areas
    assert gaps["LLM APIs"]["current_proficiency"] == "Beginner"
    # Specific unmentioned tools must NOT be falsely marked as learned
    assert gaps["Python"]["current_proficiency"] == "Not Specified"
    assert gaps["PyTorch"]["current_proficiency"] == "Not Specified"


@pytest.mark.parametrize(
    "name,edu,field,skills,prof,interests,target,hrs,months",
    [
        (
            "Student A",
            "Undergraduate (BS/BSc)",
            "Computer Science",
            ["Artificial Intelligence"],
            "Beginner",
            ["Artificial Intelligence & LLMs"],
            "AI Engineer",
            2.0,
            6,
        ),
        (
            "Student B",
            "Working Professional",
            "Web Development",
            ["HTML", "CSS", "JavaScript", "React"],
            "Intermediate",
            ["Artificial Intelligence & LLMs", "Web & Frontend Development"],
            "AI Engineer",
            3.0,
            6,
        ),
        (
            "Student C",
            "Graduate (MS/MSc)",
            "Business Administration",
            ["Excel"],
            "Beginner",
            ["Data & Analytics"],
            "Data Scientist",
            1.0,
            3,
        ),
        (
            "Student D",
            "Graduate (MS/MSc)",
            "Computer Science",
            ["Python", "Scikit-learn", "PyTorch", "SQL"],
            "Advanced",
            ["Artificial Intelligence & LLMs"],
            "Machine Learning Engineer",
            4.0,
            12,
        ),
        (
            "Student E",
            "Undergraduate (BS/BSc)",
            "Software Engineering",
            ["HTML", "Python"],
            "Beginner",
            ["Web & Frontend Development", "Artificial Intelligence & LLMs"],
            "Full Stack Developer",
            2.0,
            6,
        ),
    ],
)
def test_five_diverse_profiles_a_to_e(
    name: str,
    edu: str,
    field: str,
    skills: list[str],
    prof: str,
    interests: list[str],
    target: str,
    hrs: float,
    months: int,
) -> None:
    profile = StudentProfile(
        student_name=name,
        education_level=edu,
        field_of_study=field,
        current_skills=skills,
        skill_proficiency={s: prof for s in skills},
        career_interests=interests,
        target_career=target,
        hours_per_day=hrs,
        duration_months=months,
        resource_preference="Mostly free, open to affordable courses",
    )
    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    res = orch.run(profile)
    roadmap = res.final_roadmap

    assert validate_final_roadmap(roadmap) == []
    assert validate_result_matches_profile(roadmap, profile) == []

    # Verify unique monthly objectives and exact month count
    month_rows = roadmap["month_wise_roadmap"]
    assert len(month_rows) == months
    focuses = [m["focus"].strip().lower() for m in month_rows]
    assert len(focuses) == len(set(focuses)), f"Duplicate monthly focus found for {name}"

    # Verify allocated hours do not exceed available budget
    total_allocated = sum(int(m["estimated_hours"]) for m in month_rows)
    assert total_allocated <= profile.total_available_hours() + 5

    # Verify PDF exports cleanly
    pdf_bytes = generate_roadmap_pdf(roadmap, profile)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1500


def test_data_scientist_regression_profile() -> None:
    profile = StudentProfile(
        student_name="Zainab Raza",
        education_level="Undergraduate (BS/BSc)",
        field_of_study="Software Engineering",
        current_skills=["Web Development"],
        skill_proficiency={"Web Development": "Intermediate"},
        career_interests=["Data & Analytics", "Web & Frontend Development"],
        target_career="Data Scientist",
        hours_per_day=2.0,
        study_days_per_week=5,
        duration_months=6,
        resource_preference="Free resources only",
    )
    assert profile.total_available_hours() == 260

    orch = MultiAgentOrchestrator(LLMClient(mode="demo"))
    res = orch.run(profile)
    roadmap = res.final_roadmap

    # 1. Transferable Web Development included with Intermediate proficiency; unmentioned skills = Not Specified
    gaps = {g["skill"]: g for g in roadmap["skill_gap_analysis"]}
    assert "Web Development (Transferable)" in gaps
    assert gaps["Web Development (Transferable)"]["current_proficiency"] == "Intermediate"
    assert gaps["Python"]["current_proficiency"] == "Not Specified"
    assert gaps["SQL"]["current_proficiency"] == "Not Specified"
    assert gaps["Statistics and Probability"]["current_proficiency"] == "Not Specified"
    assert gaps["Machine Learning (Scikit-learn)"]["current_proficiency"] == "Not Specified"

    # 2. Standardized required proficiency labels
    valid_labels = {"Beginner", "Intermediate", "Advanced", "Expert"}
    for g in roadmap["skill_gap_analysis"]:
        assert g["required_proficiency"] in valid_labels

    # 3 & 4. Data Scientist 6-month sequence & project alignment
    months = roadmap["month_wise_roadmap"]
    assert len(months) == 6
    expected_projects = [
        "Python and SQL Practice Exercises",
        "Sales Data Analysis",
        "A/B Testing Analysis Notebook",
        "Customer Churn Prediction",
        "End-to-End Machine Learning Pipeline",
        "Interactive Data Science Dashboard",
    ]
    assert [m["mini_project"] for m in months] == expected_projects
    assert "Python and SQL" in months[0]["focus"]
    assert "Streamlit" in months[5]["focus"]

    # 5. No generic project problem statements
    for proj in roadmap["practical_projects"]:
        assert "Learners and teams need a practical" not in proj["problem_statement"]

    # 6. Dedicated verified resources for SQL, Stats, Matplotlib/Seaborn, Data Cleaning, Feature Eng, Model Eval
    res_urls = " ".join(r["url"] for r in roadmap["learning_resources"]["verified_resources"])
    for expected_domain in ("sqlbolt.com", "khanacademy.org", "matplotlib.org", "seaborn.pydata.org", "missing_data.html", "preprocessing.html", "model_evaluation.html"):
        assert expected_domain in res_urls

    # 7. Hour consistency (<= 260 total hours)
    assert sum(m["estimated_hours"] for m in months) <= 260

    # 8. Landscape PDF generation succeeds cleanly
    pdf_bytes = generate_roadmap_pdf(roadmap, profile)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 2000


def test_no_automatic_pdf_generation_or_download_across_modes(monkeypatch: pytest.MonkeyPatch) -> None:
    from streamlit.testing.v1 import AppTest
    import utils.pdf_exporter as pdf_exporter

    call_count = 0
    original_fn = pdf_exporter.generate_roadmap_pdf

    def tracked_pdf(roadmap, profile):
        nonlocal call_count
        call_count += 1
        return original_fn(roadmap, profile)

    monkeypatch.setattr(pdf_exporter, "generate_roadmap_pdf", tracked_pdf)

    app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))
    at = AppTest.from_file(app_path, default_timeout=30)

    # 1. Open app (Student Profile): no PDF generation/download
    at.run()
    assert not at.exception
    assert call_count == 0

    # 2. Switch to another mode (Demo Mode): no PDF generation/download
    at.sidebar.segmented_control[0].set_value("Demo Mode").run()
    assert call_count == 0

    # 3. Switch to another mode and back: no PDF generation/download
    at.sidebar.segmented_control[0].set_value("OpenAI").run()
    assert call_count == 0
    at.sidebar.segmented_control[0].set_value("Demo Mode").run()
    assert call_count == 0

    # 4. Generate a career roadmap: no automatic PDF generation/download
    at.text_input(key="student_name").set_value("Zainab Raza").run()
    at.text_input(key="field_of_study").set_value("Software Engineering").run()
    at.multiselect(key="selected_skills").set_value(["Web Development"]).run()
    at.multiselect(key="career_interests").set_value(["Data & Analytics"]).run()
    at.selectbox(key="target_career_choice").set_value("Data Scientist").run()
    submit_btn = [b for b in at.button if "Generate My Career Roadmap" in b.label][0]
    submit_btn.click().run()
    assert not at.exception
    assert call_count == 0

    # 5. Navigate back to Student Profile & update field: no PDF generation/download
    at.segmented_control(key="top_nav_pills").set_value("Student Profile").run()
    at.text_area(key="additional_goals").set_value("Updated goal")
    at.run()
    assert call_count == 0

    # 6. Navigate to Personalized Roadmap & refresh: no PDF generation/download
    at.segmented_control(key="top_nav_pills").set_value("Personalized Roadmap").run()
    at.run()
    assert call_count == 0

    # 7. Explicit user-initiated PDF export works
    res = at.session_state["workflow_result"]
    pdf_bytes = pdf_exporter.generate_roadmap_pdf(res.final_roadmap, res.profile)
    assert call_count == 1
    assert pdf_bytes.startswith(b"%PDF")


@pytest.mark.parametrize(
    "edu_choice,custom_edu,field,custom_interest,target_choice,custom_target,skills,dur_choice,custom_dur,budget",
    [
        # Test A: Self-Taught, AI Automation for Healthcare, AI Healthcare Consultant, Python+Prompt Eng, 9 mo, Scholarship-Based
        (
            "Self-Taught",
            "",
            "Healthcare Technology",
            "AI Automation for Healthcare",
            "Other / Enter Your Own Career",
            "AI Healthcare Consultant",
            ["Python", "Prompt Engineering"],
            "Custom",
            9,
            "Scholarship-Based Learning",
        ),
        # Test B: Other — Environmental Sciences, Climate Technology, Climate Data Scientist, Research+Statistics, 18 mo
        (
            "Other",
            "Environmental Sciences",
            "Environmental Sciences",
            "Climate Technology",
            "Other / Enter Your Own Career",
            "Climate Data Scientist",
            ["Research", "Statistics"],
            "Custom",
            18,
            "Free Resources Only",
        ),
        # Test C: Undergraduate, Web Development and AI, AI-Powered Full Stack Developer, React/Next.js/JS, 4 mo
        (
            "Undergraduate (BS/BSc)",
            "",
            "Computer Science",
            "Web Development and AI",
            "Other / Enter Your Own Career",
            "AI-Powered Full Stack Developer",
            ["React", "Next.js", "JavaScript"],
            "Custom",
            4,
            "Balanced Free and Paid Resources",
        ),
        # Test D: High School, Business & Entrepreneurship, E-commerce Business Consultant, Sales+Communication, 12 mo
        (
            "High School / Intermediate",
            "",
            "Commerce",
            "Business & Entrepreneurship",
            "Other / Enter Your Own Career",
            "E-commerce Business Consultant",
            ["Sales", "Communication"],
            12,
            12,
            "Free Resources Only",
        ),
    ],
)
def test_custom_dynamic_inputs_frontend_to_final_report(
    edu_choice: str,
    custom_edu: str,
    field: str,
    custom_interest: str,
    target_choice: str,
    custom_target: str,
    skills: list[str],
    dur_choice,
    custom_dur: int,
    budget: str,
) -> None:
    from streamlit.testing.v1 import AppTest

    app_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))
    at = AppTest.from_file(app_path, default_timeout=30)
    at.run()
    at.sidebar.segmented_control[0].set_value("Demo Mode").run()

    at.selectbox(key="education_level").set_value(edu_choice).run()
    if edu_choice == "Other":
        at.text_input(key="custom_education_level").set_value(custom_edu).run()

    at.text_input(key="field_of_study").set_value(field).run()

    # Add custom interest via "+ Add Custom Interest"
    if custom_interest in at.multiselect(key="career_interests").options:
        at.multiselect(key="career_interests").set_value([custom_interest]).run()
    else:
        at.text_input(key="new_custom_interest").set_value(custom_interest).run()
        at.button(key="add_custom_interest_btn").click().run()
        assert custom_interest in at.session_state["career_interests"]

    at.multiselect(key="selected_skills").set_value(skills).run()

    at.selectbox(key="target_career_choice").set_value(target_choice).run()
    if target_choice == "Other / Enter Your Own Career":
        at.text_input(key="custom_target_career").set_value(custom_target).run()

    at.segmented_control(key="duration_choice").set_value(dur_choice).run()
    if dur_choice == "Custom":
        at.number_input(key="custom_duration_months").set_value(custom_dur).run()

    at.selectbox(key="resource_preference").set_value(budget).run()

    at.button(key="generate_roadmap_btn").click().run()
    assert not at.exception
    assert not at.error

    res = at.session_state["workflow_result"]
    assert res is not None
    expected_edu = custom_edu if edu_choice == "Other" else edu_choice
    assert res.profile.education_level == expected_edu
    assert custom_interest in res.profile.career_interests
    assert res.profile.target_career == custom_target
    assert res.profile.duration_months == custom_dur
    assert res.profile.resource_preference == budget
    assert res.final_roadmap["recommended_career"] == custom_target
    assert len(res.final_roadmap["month_wise_roadmap"]) == custom_dur
    assert validate_final_roadmap(res.final_roadmap) == []
