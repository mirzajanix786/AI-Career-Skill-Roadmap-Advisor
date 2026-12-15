from __future__ import annotations

from typing import Any, Dict, List, Tuple

from knowledge_base import CareerKnowledgeBase
from models import StudentProfile

# Broad or related skill mappings:
# A broad skill provides foundational exposure to related conceptual areas,
# NEVER falsely marking specific libraries (e.g., PyTorch, TensorFlow, FastAPI) as learned.
BROAD_SKILL_EXPOSURE: Dict[str, List[str]] = {
    "artificial intelligence": [
        "machine learning",
        "regression and classification",
        "neural networks",
        "llm apis",
        "prompt engineering",
        "retrieval-augmented generation",
    ],
    "ai": [
        "machine learning",
        "neural networks",
        "llm apis",
        "prompt engineering",
    ],
    "machine learning": [
        "regression and classification",
        "model evaluation",
        "feature engineering",
        "neural networks",
    ],
    "deep learning": [
        "neural networks",
        "computer vision fundamentals",
    ],
    "web development": [
        "html5",
        "css3",
        "javascript",
        "rest apis",
        "git",
        "application deployment",
    ],
    "frontend": ["html5", "css3", "javascript", "react"],
    "backend": ["rest apis", "sql", "testing and debugging", "fastapi"],
    "programming": ["python", "data structures", "git"],
    "data analysis": ["pandas", "data cleaning", "sql", "data visualization", "descriptive statistics"],
    "statistics": ["probability and statistics", "descriptive statistics", "model evaluation"],
    "networking": ["computer networking", "operating system security"],
    "linux": ["linux", "bash scripting", "docker"],
}

EXACT_ALIASES: Dict[str, List[str]] = {
    "python": ["python"],
    "git": ["git", "version control"],
    "sql": ["sql", "database"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "javascript": ["javascript", "js", "es6"],
    "js": ["javascript"],
    "react": ["react", "next.js"],
    "nextjs": ["react", "next.js"],
    "next.js": ["react", "next.js"],
    "fastapi": ["fastapi", "rest apis"],
    "pytorch": ["pytorch"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "sklearn": ["scikit-learn"],
    "numpy": ["numpy"],
    "pandas": ["pandas"],
    "excel": ["excel", "spreadsheets"],
    "docker": ["docker"],
    "figma": ["figma", "prototyping"],
}

# Verified, trustworthy official docs / free beginner resources (never invented)
VERIFIED_SKILL_RESOURCES: Dict[str, Dict[str, str]] = {
    "Python": {
        "title": "Python Official Tutorial",
        "url": "https://docs.python.org/3/tutorial/",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Git and Version Control": {
        "title": "Git Official Documentation & Book",
        "url": "https://git-scm.com/doc",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "NumPy": {
        "title": "NumPy Quickstart Tutorial",
        "url": "https://numpy.org/doc/stable/user/quickstart.html",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Pandas": {
        "title": "Pandas Getting Started Tutorials",
        "url": "https://pandas.pydata.org/docs/getting_started/index.html",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Scikit-learn": {
        "title": "Scikit-learn User Guide & Tutorials",
        "url": "https://scikit-learn.org/stable/user_guide.html",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
    "PyTorch": {
        "title": "PyTorch Official Beginner Tutorials",
        "url": "https://pytorch.org/tutorials/",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
    "LLM APIs": {
        "title": "Google Gemini API Documentation",
        "url": "https://ai.google.dev/gemini-api/docs",
        "type": "Free (Official Docs)",
        "level": "Beginner-Intermediate",
    },
    "FastAPI": {
        "title": "FastAPI Official User Guide",
        "url": "https://fastapi.tiangolo.com/tutorial/",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
    "SQL": {
        "title": "SQLBolt Interactive SQL Lessons",
        "url": "https://sqlbolt.com/",
        "type": "Free (Interactive Lessons)",
        "level": "Beginner",
    },
    "Statistics and Probability": {
        "title": "Khan Academy: Statistics and Probability",
        "url": "https://www.khanacademy.org/math/statistics-probability",
        "type": "Free (Course)",
        "level": "Beginner",
    },
    "Data Visualization": {
        "title": "Matplotlib & Seaborn Official Tutorials",
        "url": "https://seaborn.pydata.org/tutorial.html",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Data Cleaning": {
        "title": "Pandas User Guide: Working with Missing Data",
        "url": "https://pandas.pydata.org/docs/user_guide/missing_data.html",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Feature Engineering": {
        "title": "Scikit-learn Preprocessing & Feature Engineering",
        "url": "https://scikit-learn.org/stable/modules/preprocessing.html",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
    "Model Evaluation": {
        "title": "Scikit-learn Model Evaluation & Scoring",
        "url": "https://scikit-learn.org/stable/modules/model_evaluation.html",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
    "Deployment (Streamlit)": {
        "title": "Streamlit Official Documentation",
        "url": "https://docs.streamlit.io/",
        "type": "Free (Official Docs)",
        "level": "Beginner-Intermediate",
    },
    "React / Next.js": {
        "title": "React Official Learn Documentation",
        "url": "https://react.dev/learn",
        "type": "Free (Official Docs)",
        "level": "Beginner",
    },
    "Docker": {
        "title": "Docker Official Getting Started Guide",
        "url": "https://docs.docker.com/get-started/",
        "type": "Free (Official Docs)",
        "level": "Intermediate",
    },
}


def _has_no_experience_markers(skills: List[str]) -> bool:
    joined = " ".join(s.lower().strip() for s in skills)
    return joined in ("none", "none / beginner", "no experience", "nothing", "")


def categorize_required_skills(
    profile: StudentProfile,
    kb_career: Dict[str, Any],
) -> Dict[str, Any]:
    """Return categorized technical skills + soft skills + transferable skills."""
    tech_all: List[str] = list(kb_career.get("required_technical_skills", []))
    soft_all: List[str] = list(kb_career.get("required_soft_skills", []))
    categorized = dict(kb_career.get("categorized_skills", {}))

    if not categorized:
        categorized = {"Core Technical Skills": tech_all}

    # Add cross-interest transferable combination if student has Web + AI interests
    interests_lower = " ".join(profile.career_interests).lower()
    transferable: List[str] = []
    if ("ai" in interests_lower or "llm" in interests_lower) and "web" in interests_lower:
        transferable.append("Full-Stack AI Integration (React/Next.js frontend + Python/FastAPI LLM backend)")
    if "data" in interests_lower and ("business" in profile.field_of_study.lower()):
        transferable.append("Business KPI Framing & Stakeholder Data Storytelling")
    if any("web" in s.lower() or "html" in s.lower() or "javascript" in s.lower() for s in profile.current_skills):
        transferable.append("Frontend / Web UI Prototyping for AI & Data Demos")
    if any("python" in s.lower() for s in profile.current_skills):
        transferable.append("Python Scripting & Automation Foundations")

    return {
        "technical": tech_all,
        "soft": soft_all,
        "categorized_technical": categorized,
        "transferable_skills": transferable,
    }


def _assess_single_skill(
    req_skill: str,
    profile: StudentProfile,
) -> Tuple[str, str, str]:
    """
    Determine (current_proficiency, gap_level, justification) for one required skill.
    Distinguishes: Beginner, Intermediate, Advanced, Not Specified, No Relevant Experience.
    """
    req_lower = req_skill.lower()
    if _has_no_experience_markers(profile.current_skills):
        return (
            "No Relevant Experience",
            "High",
            "No prior experience reported; start with structured beginner fundamentals.",
        )

    # 1. Direct or alias match
    for raw_skill in profile.current_skills:
        sk_lower = raw_skill.strip().lower()
        if not sk_lower:
            continue
        lvl = profile.skill_proficiency.get(raw_skill, "Not Specified")
        aliases = EXACT_ALIASES.get(sk_lower, [sk_lower])
        if any(alias in req_lower for alias in aliases) or req_lower in sk_lower:
            if lvl == "Advanced":
                return ("Advanced", "Low", f"Strong existing {raw_skill} proficiency; focus on applied system design.")
            if lvl == "Intermediate":
                return ("Intermediate", "Low", f"Solid {raw_skill} foundation; reinforce with target-career projects.")
            if lvl == "Beginner":
                return ("Beginner", "Medium", f"Initial {raw_skill} familiarity; practice core workflows and exercises.")
            return ("Not Specified", "Medium", f"Mentioned {raw_skill} without confirmed depth; verify fundamentals.")

    # 2. Broad-skill conceptual exposure (never marks specific frameworks like PyTorch/TensorFlow as learned)
    specific_tools = ("pytorch", "tensorflow", "scikit-learn", "fastapi", "docker", "vector", "sql", "pandas", "numpy")
    for raw_skill in profile.current_skills:
        sk_lower = raw_skill.strip().lower()
        exposed_areas = BROAD_SKILL_EXPOSURE.get(sk_lower, [])
        if any(area in req_lower for area in exposed_areas) and not any(t in req_lower for t in specific_tools):
            lvl = profile.skill_proficiency.get(raw_skill, "Beginner")
            return (
                "Beginner" if lvl in ("Beginner", "Intermediate", "Advanced") else "Not Specified",
                "Medium",
                f"Broad '{raw_skill}' background provides conceptual exposure, but hands-on implementation is still needed.",
            )

    # 3. Unmentioned skill: use Not Specified unless student explicitly reported no experience.
    # Never infer Python, SQL, Statistics, ML, Git, or Jupyter proficiency without evidence.
    return (
        "Not Specified",
        "High",
        f"Not mentioned in current skills; verify baseline and learn {req_skill} step-by-step.",
    )


def _standardized_required_proficiency(
    duration_months: int,
    overall_proficiency: str,
    idx: int,
) -> str:
    """Return only standardized proficiency labels: Beginner, Intermediate, Advanced, Expert."""
    if duration_months <= 3:
        return "Beginner" if idx >= 4 else "Intermediate"
    if duration_months <= 6:
        return "Intermediate"
    return "Advanced" if (overall_proficiency in ("Intermediate", "Advanced") and idx < 6) else "Intermediate"


def build_skill_gap_analysis(
    profile: StudentProfile,
    kb_career: Dict[str, Any],
) -> List[Dict[str, str]]:
    """Produce structured, justified skill-gap analysis rows including transferable entered skills."""
    req_tech: List[str] = list(kb_career.get("required_technical_skills", []))
    categorized: Dict[str, List[str]] = kb_career.get("categorized_skills", {})
    skill_to_cat: Dict[str, str] = {}
    for cat, items in categorized.items():
        for item in items:
            skill_to_cat[item] = cat

    overall = profile.overall_proficiency()
    selected_skills = req_tech[:14] if profile.duration_months <= 4 else (req_tech[:20] if profile.duration_months <= 8 else req_tech)

    # Enrich required skills dynamically for custom domain careers (e.g. Healthcare, Climate, E-commerce)
    if kb_career.get("is_custom_career"):
        custom_lower = f"{profile.target_career} {' '.join(profile.career_interests)}".lower()
        domain_extras: List[str] = []
        if any(k in custom_lower for k in ("healthcare", "medical", "clinical")):
            domain_extras = ["Healthcare Data Privacy & Compliance", "Clinical Workflow Integration"]
        elif any(k in custom_lower for k in ("climate", "environment", "sustainability")):
            domain_extras = ["Environmental & Time-Series Data Analysis", "Geospatial Data Basics"]
        elif any(k in custom_lower for k in ("e-commerce", "ecommerce", "business", "consultant")):
            domain_extras = ["E-Commerce Funnel & Conversion Analytics", "Client Advisory & ROI Presentation"]
        elif any(k in custom_lower for k in ("full stack", "web")) and "ai" in custom_lower:
            domain_extras = ["React / Next.js Frontend Integration", "LLM APIs & Prompt Engineering"]
        for extra in domain_extras:
            if extra not in selected_skills:
                selected_skills.append(extra)

    gaps: List[Dict[str, str]] = []
    matched_entered_skills = set()

    for idx, skill in enumerate(selected_skills):
        cur_prof, gap_lvl, reason = _assess_single_skill(skill, profile)
        target_prof = _standardized_required_proficiency(profile.duration_months, overall, idx)
        category = skill_to_cat.get(skill, "Core Competency")

        # Track which entered skills matched a required skill directly
        for raw_skill in profile.current_skills:
            sk_l = raw_skill.strip().lower()
            aliases = EXACT_ALIASES.get(sk_l, [sk_l])
            if any(a in skill.lower() for a in aliases) or skill.lower() in sk_l:
                matched_entered_skills.add(raw_skill.strip())

        action = (
            f"Deepen {skill} through an applied {kb_career['title']} project."
            if gap_lvl == "Low"
            else (
                f"Review fundamentals and complete hands-on {skill} exercises."
                if gap_lvl == "Medium"
                else f"Start {skill} from beginner fundamentals before advancing to applied projects."
            )
        )
        gaps.append(
            {
                "skill": skill,
                "category": category,
                "current_proficiency": cur_prof,
                "required_proficiency": target_prof,
                "gap_level": gap_lvl,
                "importance": f"Essential in {category} for {kb_career['title']} workflows.",
                "recommended_action": action,
                "current_level": cur_prof,
                "target_level": target_prof,
                "priority": gap_lvl,
                "gap_note": reason,
            }
        )

    # Include entered transferable skills not already listed in required_technical_skills
    if not _has_no_experience_markers(profile.current_skills):
        for raw_skill in profile.current_skills:
            clean = raw_skill.strip()
            if not clean or clean in matched_entered_skills:
                continue
            cur_lvl = profile.skill_proficiency.get(raw_skill, "Not Specified")
            if cur_lvl not in ("Beginner", "Intermediate", "Advanced", "Expert"):
                cur_lvl = "Not Specified"
            gaps.append(
                {
                    "skill": f"{clean} (Transferable)",
                    "category": "Transferable Skill",
                    "current_proficiency": cur_lvl,
                    "required_proficiency": "Beginner",
                    "gap_level": "Low",
                    "importance": f"Provides practical engineering and UI/product context useful in {kb_career['title']} work.",
                    "recommended_action": f"Leverage your {cur_lvl} {clean} experience when building and deploying {kb_career['title']} dashboards or APIs.",
                    "current_level": cur_lvl,
                    "target_level": "Beginner",
                    "priority": "Low",
                    "gap_note": f"Recognized transferable skill from student's profile ({cur_lvl}).",
                }
            )

    return gaps


def analyze_career_fit(
    profile: StudentProfile,
    kb: CareerKnowledgeBase,
    kb_career: Dict[str, Any],
    gaps: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Evaluate career suitability, alternatives, and realistic outcome expectations."""
    career_title = kb_career["title"]
    name = profile.student_name.strip() or "Student"
    overall = profile.overall_proficiency()
    total_hrs = profile.total_available_hours()
    high_gaps = [g["skill"] for g in gaps if g["gap_level"] == "High"]

    # Choose domain-relevant alternatives (avoiding unrelated careers)
    supporting = kb_career.get("supporting_kb_career", career_title)
    related_map: Dict[str, List[str]] = {
        "AI Engineer": ["Machine Learning Engineer", "Data Scientist", "Full Stack Developer"],
        "Machine Learning Engineer": ["AI Engineer", "Data Scientist", "Software Developer"],
        "Data Scientist": ["Data Analyst", "AI Engineer", "Machine Learning Engineer"],
        "Data Analyst": ["Data Scientist", "Software Developer", "Web Developer"],
        "Full Stack Developer": ["Web Developer", "Software Developer", "AI Engineer"],
        "Web Developer": ["Full Stack Developer", "UI/UX Designer", "Software Developer"],
        "Software Developer": ["Full Stack Developer", "Cloud Engineer", "Machine Learning Engineer"],
        "Cybersecurity Analyst": ["Cloud Engineer", "Software Developer", "Data Analyst"],
        "Cloud Engineer": ["Software Developer", "Cybersecurity Analyst", "Machine Learning Engineer"],
        "UI/UX Designer": ["Web Developer", "Full Stack Developer", "Data Analyst"],
    }
    alt_names = [c for c in related_map.get(supporting, kb.list_careers()) if c.lower() != career_title.lower()][:2]
    alternatives = [
        {
            "career": alt,
            "reason": f"Closely related to {career_title} and leverages {profile.field_of_study} and interests in {', '.join(profile.career_interests)}.",
        }
        for alt in alt_names
    ]

    # Realistic outcome expectations based on proficiency + hours + duration
    if overall in ("Beginner", "Not Sure / Need Assessment") and total_hrs <= 350:
        outcome_stage = "Learning Foundation & Internship Readiness"
        realistic_outcomes = (
            f"With {profile.schedule_summary()} starting from a {overall} level, this roadmap builds a strong "
            "**Learning Foundation** and **Project Proficiency** (foundational skills, core domain implementation, "
            "2-3 portfolio projects, and basic deployment). Expect **Internship Readiness** or entry-level preparation "
            "rather than immediate senior/full job-ready mastery without continued practice."
        )
    elif overall in ("Intermediate", "Advanced", "Expert") and total_hrs >= 400:
        outcome_stage = "Project Proficiency & Entry-Level / Junior Readiness"
        realistic_outcomes = (
            f"Building on your {overall} background with {profile.schedule_summary()}, you can realistically reach "
            "**Project Proficiency** and strong **Internship / Entry-Level Job Readiness** with production-style "
            "portfolio projects and interview preparation (with no employment guarantees)."
        )
    else:
        outcome_stage = "Foundational & Guided Project Proficiency"
        realistic_outcomes = (
            f"Given {profile.schedule_summary()}, expect solid **Learning Foundation** and **Guided Project Proficiency** "
            "across core topics, preparing you for deeper specialization or internship applications."
        )

    custom_note = ""
    if kb_career.get("is_custom_career"):
        custom_note = (
            f"\n\n**Custom Career Analysis Note:** '{career_title}' is a specialized/custom career title outside the "
            f"predefined 10-career Knowledge Base. Recommendations below combine verified context from **{supporting}** "
            "with inferred domain skills for your target role; verify local industry expectations before specializing."
        )

    goal_note = (
        f" Additional goals ('{profile.additional_goals.strip()}') are factored into project and preparation steps."
        if profile.additional_goals.strip()
        else ""
    )

    why_matches = (
        f"{career_title} aligns with {name}'s stated goal ('{profile.target_career}'), background in "
        f"{profile.field_of_study} ({profile.education_level}), and interests in {', '.join(profile.career_interests)}. "
        f"Key transferable foundation comes from {', '.join(profile.current_skills)}, while major gaps to close "
        f"include {', '.join(high_gaps[:4]) if high_gaps else 'advanced applied system integration'}.{goal_note}\n\n"
        f"**Realistic Career Outcome Expectation ({outcome_stage}):** {realistic_outcomes}{custom_note}"
    )

    return {
        "recommended_career": career_title,
        "alternative_career_options": alternatives,
        "why_this_career_matches": why_matches,
        "realistic_outcomes": realistic_outcomes,
        "outcome_stage": outcome_stage,
    }


def _ai_engineer_phases(overall: str, interests_lower: str) -> List[Dict[str, Any]]:
    """Structured beginner-to-advanced phases for AI Engineer, adapted to background & interests."""
    web_combo = "web" in interests_lower or "frontend" in interests_lower or "full stack" in interests_lower
    final_focus = (
        "FastAPI, React/Next.js AI Web Integration, Testing & Deployment"
        if web_combo
        else "FastAPI, AI Application Integration, Testing & Deployment"
    )
    final_milestone = (
        "Deploy an AI-powered web application with a React/Next.js frontend and FastAPI backend"
        if web_combo
        else "Deploy a complete AI-powered application with a usable frontend and FastAPI backend"
    )
    return [
        {
            "focus": "Python Fundamentals, Programming Logic and Git",
            "topics": ["Python syntax & functions", "Control flow & OOP basics", "Git & GitHub workflows"],
            "activities": ["Write modular Python scripts", "Practice Git branching and commits"],
            "exercises": ["15 Python logic & file-handling exercises", "Push structured code to GitHub"],
            "mini_project": "CLI Study & Expense Tracker in Python",
            "milestone": "Build small Python applications and complete programming exercises with clean Git history.",
            "criteria": "All CLI functions tested and repository pushed with a clear README.",
        },
        {
            "focus": "Data Structures, NumPy, Pandas and Mathematics Fundamentals",
            "topics": ["Data structures (lists, dicts, sets)", "Linear algebra & probability basics", "NumPy & Pandas data cleaning"],
            "activities": ["Analyze real CSV datasets", "Implement vector/matrix operations in NumPy"],
            "exercises": ["Data cleaning & aggregation drills in Pandas", "Probability & summary-statistics notebook"],
            "mini_project": "Exploratory Student Performance Data Analysis Notebook",
            "milestone": "Complete a small data analysis project with cleaned data and clear visual insights.",
            "criteria": "Reproducible notebook with zero unhandled missing values and documented findings.",
        },
        {
            "focus": "Classical Machine Learning with Scikit-learn",
            "topics": ["Regression & Classification", "Feature engineering", "Train/test split & Model evaluation"],
            "activities": ["Compare baseline vs tuned Scikit-learn models", "Evaluate precision, recall, RMSE"],
            "exercises": ["Cross-validation and confusion-matrix exercises", "Feature scaling pipeline lab"],
            "mini_project": "Student Exam Score & Risk Prediction Model",
            "milestone": "Build and evaluate a prediction model using Scikit-learn pipelines and metrics.",
            "criteria": "Documented evaluation metrics comparing at least two ML models.",
        },
        {
            "focus": "Neural Networks, Deep Learning and PyTorch",
            "topics": ["Neural network fundamentals", "Backpropagation & training loops", "PyTorch tensors & Computer Vision basics"],
            "activities": ["Build a PyTorch training/validation loop", "Experiment with pretrained CNN transfer learning"],
            "exercises": ["Tensor shape & autograd drills", "Plot training vs validation loss curves"],
            "mini_project": "Image Classification App with PyTorch",
            "milestone": "Build an image classification project and evaluate accuracy on unseen validation images.",
            "criteria": "Saved model weights and clean inference script tested on sample images.",
        },
        {
            "focus": "LLM APIs, Prompt Engineering, Embeddings and RAG Fundamentals",
            "topics": ["LLM API integration", "Structured prompt engineering", "Embeddings, Vector Databases & RAG"],
            "activities": ["Chunk documents and store embeddings", "Evaluate RAG answer grounding and citations"],
            "exercises": ["Compare zero-shot vs few-shot prompts", "Test retrieval top-k relevance"],
            "mini_project": "Document-Based Question-Answering Assistant (RAG)",
            "milestone": "Build a document-based question-answering assistant that retrieves relevant context.",
            "criteria": "Assistant answers user queries grounded in uploaded documents without fabricated citations.",
        },
        {
            "focus": final_focus,
            "topics": ["FastAPI REST endpoints", "Testing & debugging AI pipelines", "Basic Docker & application deployment"],
            "activities": ["Wrap AI/RAG logic in FastAPI with Pydantic validation", "Write pytest endpoint tests and deploy"],
            "exercises": ["API error-handling & timeout tests", "Containerize app with a Dockerfile"],
            "mini_project": "End-to-End Deployed AI Assistant Web App",
            "milestone": final_milestone,
            "criteria": "Live or locally reproducible app with automated tests, error handling, and portfolio README.",
        },
    ]


def _generic_career_phases(kb_career: Dict[str, Any], profile: StudentProfile) -> List[Dict[str, Any]]:
    """Build 6 distinct, progressive phases for any career in the Knowledge Base."""
    title = kb_career["title"]
    seq: List[str] = list(kb_career.get("beginner_learning_sequence", []))
    tech: List[str] = list(kb_career.get("required_technical_skills", []))
    projects = list(kb_career.get("suggested_practical_projects", []))

    base_titles = seq + [f"{title} Testing, Portfolio & Deployment Readiness"]
    phases: List[Dict[str, Any]] = []
    chunk = max(1, len(tech) // 6)

    for idx in range(6):
        focus = base_titles[idx] if idx < len(base_titles) else f"{title} Capstone Integration & Review (Phase {idx + 1})"
        start = min(idx * chunk, max(0, len(tech) - 2))
        topics = tech[start : start + 3] or tech[:2]
        proj = projects[idx % len(projects)] if projects else {"title": f"{title} Mini-Project {idx + 1}"}
        phases.append(
            {
                "focus": focus,
                "topics": topics,
                "activities": [f"Study core concepts of {topics[0]}", f"Apply {topics[-1]} in guided labs"],
                "exercises": [f"Complete 3-5 practice exercises on {', '.join(topics[:2])}"],
                "mini_project": f"{proj['title']} (Milestone {idx + 1})" if idx >= 3 else f"Focused {topics[0]} Lab Project",
                "milestone": f"Complete hands-on artifact demonstrating {focus}.",
                "criteria": f"Verified working output and documented notes for {', '.join(topics[:2])}.",
            }
        )
    return phases


def _data_scientist_phases() -> List[Dict[str, Any]]:
    """Progressive 6-phase Data Scientist curriculum with aligned projects & milestones."""
    return [
        {
            "focus": "Python and SQL Fundamentals",
            "topics": ["Python syntax, functions & data structures", "SQL fundamentals (SELECT, WHERE, JOIN, GROUP BY)"],
            "activities": ["Write foundational Python scripts", "Practice relational table queries in SQLite/SQLBolt"],
            "exercises": ["15 Python logic drills", "10 SQL filtering, join, and aggregation queries"],
            "mini_project": "Python and SQL Practice Exercises",
            "milestone": "Complete core Python scripting drills and foundational SQL query exercises.",
            "criteria": "All Python and SQL practice queries run cleanly and produce accurate aggregations.",
        },
        {
            "focus": "Pandas, NumPy, Data Cleaning and Exploratory Data Analysis",
            "topics": ["NumPy arrays", "Pandas DataFrames & Data Cleaning", "Exploratory Data Analysis (EDA)"],
            "activities": ["Handle missing values, duplicates, and data types", "Compute group summaries and trends"],
            "exercises": ["Clean a raw CSV dataset with missing/inconsistent values", "Run summary statistics in Pandas"],
            "mini_project": "Sales Data Analysis",
            "milestone": "Deliver a cleaned Sales Data Analysis notebook uncovering revenue and product trends.",
            "criteria": "Zero unhandled missing values and documented exploratory insights.",
        },
        {
            "focus": "Statistics, Probability, Visualization and A/B Testing",
            "topics": ["Descriptive & inferential statistics", "Probability & hypothesis testing", "Matplotlib & Seaborn visualization"],
            "activities": ["Plot distributions and correlations", "Calculate p-values and confidence intervals for A/B tests"],
            "exercises": ["Visualize feature distributions in Seaborn", "Run a two-sample hypothesis test"],
            "mini_project": "A/B Testing Analysis Notebook",
            "milestone": "Complete an A/B Testing Analysis Notebook with statistical test results and visual charts.",
            "criteria": "Clear null/alternative hypotheses, p-value interpretation, and business recommendation.",
        },
        {
            "focus": "Supervised and Unsupervised Machine Learning",
            "topics": ["Regression & Classification (Scikit-learn)", "Clustering (K-Means) & Dimensionality Reduction", "Train/Test Split"],
            "activities": ["Train baseline classification and regression models", "Segment data using K-Means"],
            "exercises": ["Compare Logistic Regression vs Random Forest", "Evaluate cluster separation"],
            "mini_project": "Customer Churn Prediction",
            "milestone": "Build and evaluate a Customer Churn Prediction model using Scikit-learn.",
            "criteria": "Baseline and tree-based models compared on held-out test data.",
        },
        {
            "focus": "Feature Engineering and Model Evaluation",
            "topics": ["Feature Engineering & Encoding", "Cross-Validation & Hyperparameter Tuning", "Precision, Recall, ROC-AUC & RMSE"],
            "activities": ["Build Scikit-learn ColumnTransformer pipelines", "Tune models with cross-validation"],
            "exercises": ["Prevent data leakage using Pipelines", "Plot ROC-AUC and confusion matrices"],
            "mini_project": "End-to-End Machine Learning Pipeline",
            "milestone": "Deliver a leakage-free End-to-End Machine Learning Pipeline with cross-validated metrics.",
            "criteria": "Reproducible Scikit-learn Pipeline saved and validated across folds.",
        },
        {
            "focus": "Streamlit, Deployment and Portfolio Preparation",
            "topics": ["Interactive Streamlit Data Apps", "Model serialization & UI integration", "GitHub README & Portfolio Polish"],
            "activities": ["Wrap trained model and EDA charts into a Streamlit app", "Write clear portfolio READMEs"],
            "exercises": ["Test interactive user inputs and error states", "Document setup instructions"],
            "mini_project": "Interactive Data Science Dashboard",
            "milestone": "Deploy an Interactive Data Science Dashboard showcasing predictions and exploratory charts.",
            "criteria": "Working Streamlit dashboard pushed to GitHub with screenshots and reproducible setup.",
        },
    ]


def build_month_wise_roadmap(
    profile: StudentProfile,
    kb_career: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Generate a unique, logically ordered month-wise roadmap for 3, 6, or 12 months,
    with aligned milestones and hour allocations that never exceed total_available_hours().
    Project hours are explicitly included inside monthly study allocations (no double counting).
    """
    career_key = kb_career.get("supporting_kb_career", kb_career["title"])
    overall = profile.overall_proficiency()
    interests_lower = " ".join(profile.career_interests).lower()

    if career_key == "AI Engineer":
        base_phases = _ai_engineer_phases(overall, interests_lower)
    elif career_key == "Data Scientist":
        base_phases = _data_scientist_phases()
    else:
        base_phases = _generic_career_phases(kb_career, profile)

    duration = max(1, profile.duration_months)
    monthly_budget = profile.monthly_hours()

    selected_phases: List[Dict[str, Any]] = []
    if duration == 3:
        pairs = [(0, 1), (2, 3), (4, 5)]
        for i, (a, b) in enumerate(pairs, start=1):
            pa, pb = base_phases[a], base_phases[b]
            selected_phases.append(
                {
                    "month": f"Month {i}",
                    "focus": f"{pa['focus']} + {pb['focus']}",
                    "topics": (pa["topics"][:2] + pb["topics"][:2]),
                    "learning_activities": pa["activities"][:1] + pb["activities"][:1],
                    "practical_exercises": pa["exercises"][:1] + pb["exercises"][:1],
                    "mini_project": pb["mini_project"],
                    "milestone": pb["milestone"],
                    "expected_deliverable": pb["milestone"],
                    "estimated_hours": monthly_budget,
                    "completion_criteria": pb["criteria"],
                }
            )
    elif duration < 6:
        # Dynamic 1, 2, 4, or 5 month mapping with unique objectives
        for i in range(1, duration + 1):
            phase_idx = min(len(base_phases) - 1, int((i - 1) * len(base_phases) / duration))
            p = base_phases[phase_idx]
            focus_title = f"{p['focus']} (Accelerated Phase {i})" if i > 1 and base_phases[phase_idx]['focus'] in [s['focus'] for s in selected_phases] else p["focus"]
            selected_phases.append(
                {
                    "month": f"Month {i}",
                    "focus": focus_title,
                    "topics": p["topics"],
                    "learning_activities": p["activities"],
                    "practical_exercises": p["exercises"],
                    "mini_project": p["mini_project"],
                    "milestone": p["milestone"],
                    "expected_deliverable": p["milestone"],
                    "estimated_hours": monthly_budget,
                    "completion_criteria": p["criteria"],
                }
            )
    elif duration == 6:
        for i, p in enumerate(base_phases, start=1):
            selected_phases.append(
                {
                    "month": f"Month {i}",
                    "focus": p["focus"],
                    "topics": p["topics"],
                    "learning_activities": p["activities"],
                    "practical_exercises": p["exercises"],
                    "mini_project": p["mini_project"],
                    "milestone": p["milestone"],
                    "expected_deliverable": p["milestone"],
                    "estimated_hours": monthly_budget,
                    "completion_criteria": p["criteria"],
                }
            )
    else:
        # Dynamic 7..36 month track (including 9, 12, 18, 24 months) with guaranteed unique monthly objectives
        stage_labels = [
            "Core Concepts & Exercises",
            "Applied Mini-Project & Revision",
            "Deep Dive & Domain Case Study",
            "Testing, Optimization & Portfolio Polish",
        ]
        for m in range(1, duration + 1):
            phase_idx = min(len(base_phases) - 1, int((m - 1) * len(base_phases) / duration))
            sub_idx = (m - 1) % len(stage_labels)
            p = base_phases[phase_idx]
            focus_text = f"{p['focus']} — {stage_labels[sub_idx]} (Stage {m})"
            selected_phases.append(
                {
                    "month": f"Month {m}",
                    "focus": focus_text,
                    "topics": p["topics"],
                    "learning_activities": p["activities"],
                    "practical_exercises": p["exercises"],
                    "mini_project": p["mini_project"] if sub_idx % 2 == 1 else f"Guided Lab: {p['topics'][0]}",
                    "milestone": p["milestone"] if sub_idx % 2 == 1 else f"Complete core drills for {p['focus']}.",
                    "expected_deliverable": p["milestone"],
                    "estimated_hours": monthly_budget,
                    "completion_criteria": p["criteria"],
                }
            )

    return selected_phases


def build_practical_projects(
    profile: StudentProfile,
    kb_career: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """Build detailed, level-appropriate project recommendations combining student interests."""
    overall = profile.overall_proficiency()
    interests_lower = " ".join(profile.career_interests).lower()
    career_title = kb_career["title"]

    projects: List[Dict[str, Any]] = []
    for idx, p in enumerate(kb_career.get("suggested_practical_projects", [])):
        diff = "Beginner" if idx == 0 else ("Intermediate" if idx == 1 else ("Intermediate" if overall == "Beginner" else "Advanced"))
        est_hours = 18 if diff == "Beginner" else (26 if diff == "Intermediate" else 34)
        problem_stmt = p.get("problem_statement") or (
            f"Teams working on {career_title} tasks need a reliable, reproducible solution to: {p['description']}"
        )
        projects.append(
            {
                "title": p["title"],
                "problem_statement": problem_stmt,
                "objective": p["description"],
                "difficulty": diff,
                "technologies": p.get("skills_practiced", []),
                "skills": p.get("skills_practiced", []),
                "estimated_hours": est_hours,
                "hours_note": "Included within monthly roadmap study hours (not extra).",
                "steps": [
                    "Define inputs, outputs, and folder structure in Git.",
                    f"Implement core logic using {p.get('skills_practiced', ['Python'])[0]}.",
                    "Add validation, evaluation checks, and a clear README.",
                ],
                "expected_result": f"A working, documented {p['title']} repository ready for portfolio review.",
                "github_value": f"Demonstrates hands-on {career_title} problem-solving and reproducible engineering.",
            }
        )

    # Cross-interest project when Web + AI are combined
    if ("ai" in interests_lower or "llm" in interests_lower) and ("web" in interests_lower or "full stack" in interests_lower):
        projects.append(
            {
                "title": "AI Chatbot with Next.js and FastAPI",
                "problem_statement": "Users need a responsive web interface to interact reliably with an LLM backend.",
                "objective": "Connect a React/Next.js chat UI to a Python FastAPI service with structured error handling.",
                "difficulty": "Intermediate",
                "technologies": ["Next.js", "React", "FastAPI", "Python", "LLM APIs"],
                "skills": ["React / Next.js", "FastAPI", "LLM APIs"],
                "estimated_hours": 30,
                "steps": [
                    "Build FastAPI /chat endpoint with request/response schema validation.",
                    "Build Next.js chat UI with loading and error states.",
                    "Write endpoint tests and document local setup.",
                ],
                "expected_result": "Full-stack AI web application combining frontend and backend skills.",
                "github_value": "Directly showcases cross-disciplinary Web + AI engineering capability.",
            }
        )

    return projects[:3]


def build_learning_resources(
    profile: StudentProfile,
    kb_career: Dict[str, Any],
    gaps: List[Dict[str, str]],
) -> Dict[str, Any]:
    """Return verified Knowledge Base + skill-mapped resources without inventing URLs."""
    verified: List[Dict[str, str]] = []
    seen_urls = set()

    for r in kb_career.get("verified_learning_resources", []):
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            verified.append(dict(r))

    for g in gaps:
        skill = g["skill"]
        for key, res in VERIFIED_SKILL_RESOURCES.items():
            if key.lower() in skill.lower() or skill.lower() in key.lower():
                if res["url"] not in seen_urls:
                    seen_urls.add(res["url"])
                    verified.append(
                        {
                            "title": res["title"],
                            "url": res["url"],
                            "type": res["type"],
                            "source": f"{res['level']} | Skill: {skill}",
                        }
                    )

    high_or_med = [g["skill"] for g in gaps if g["gap_level"] in ("High", "Medium")][:6]
    search_topics = [
        f"Beginner tutorial and practice exercises for: {s}" for s in high_or_med
    ]
    return {
        "verified_resources": verified,
        "ai_suggested_topics": search_topics,
    }


def validate_and_repair_roadmap(
    roadmap: Dict[str, Any],
    profile: StudentProfile,
    kb_career: Dict[str, Any],
    kb: CareerKnowledgeBase,
) -> Tuple[Dict[str, Any], List[str]]:
    """
    12-point validation check before rendering or exporting PDF.
    Corrects duplicate months, over-allocated hours, unverified URLs, or missing fields.
    """
    notes: List[str] = []

    # 1. Career match check (preserve custom user target careers)
    expected_career = profile.target_career.strip() if kb_career.get("is_custom_career") else kb_career["title"]
    if profile.target_career.lower() not in str(roadmap.get("recommended_career", "")).lower():
        roadmap["recommended_career"] = expected_career
        notes.append("Aligned recommended_career with student's target career.")

    # 2 & 3 & 4. Skill gap check (standardized labels + transferable entered skills)
    gaps = roadmap.get("skill_gap_analysis", [])
    valid_req_labels = {"Beginner", "Intermediate", "Advanced", "Expert"}
    has_invalid_label = any(
        isinstance(g, dict) and g.get("required_proficiency", g.get("target_level", "")) not in valid_req_labels
        for g in (gaps if isinstance(gaps, list) else [])
    )
    if not isinstance(gaps, list) or not gaps or has_invalid_label or any("gap_level" not in g for g in gaps if isinstance(g, dict)):
        roadmap["skill_gap_analysis"] = build_skill_gap_analysis(profile, kb_career)
        notes.append("Rebuilt structured skill_gap_analysis with standardized proficiency labels.")

    # 5, 6, 7 & 9. Unique monthly objectives, matching milestones, and hour budget check
    months = roadmap.get("month_wise_roadmap", [])
    seen_focus = set()
    has_duplicate = False
    total_allocated = 0
    for m in months if isinstance(months, list) else []:
        if isinstance(m, dict):
            f = str(m.get("focus", "")).strip().lower()
            if f in seen_focus or not f:
                has_duplicate = True
            seen_focus.add(f)
            total_allocated += int(m.get("estimated_hours", 0) or 0)

    if (
        not isinstance(months, list)
        or len(months) != profile.duration_months
        or has_duplicate
        or total_allocated > profile.total_available_hours() + 10
    ):
        roadmap["month_wise_roadmap"] = build_month_wise_roadmap(profile, kb_career)
        notes.append("Rebuilt month_wise_roadmap to ensure unique monthly objectives, aligned milestones, and realistic hours.")

    # 8. Projects check
    projects = roadmap.get("practical_projects", [])
    if not isinstance(projects, list) or not projects or not isinstance(projects[0], dict) or "problem_statement" not in projects[0]:
        roadmap["practical_projects"] = build_practical_projects(profile, kb_career)
        notes.append("Upgraded practical_projects with full structured metadata.")

    # 10. Verified resources check (never allow unverified URLs)
    roadmap["learning_resources"] = build_learning_resources(profile, kb_career, roadmap["skill_gap_analysis"])

    # 11. Realistic expectations check
    fit = analyze_career_fit(profile, kb, kb_career, roadmap["skill_gap_analysis"])
    if "job-ready" in str(roadmap.get("why_this_career_matches", "")).lower() and profile.overall_proficiency() == "Beginner" and profile.duration_months <= 6:
        roadmap["why_this_career_matches"] = fit["why_this_career_matches"]
        notes.append("Adjusted career outcome expectations to realistic internship/foundation readiness.")

    roadmap["validation_checks_passed"] = True
    roadmap["validation_notes"] = notes
    return roadmap, notes
