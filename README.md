# AI Career & Skill Roadmap Advisor (Parent-Child Multi-Agent System)

A modular, university-level **AI Career & Skill Roadmap Advisor** built with **Python**, **Streamlit**, **Google Gemini (`google-genai`)**, **OpenAI API (optional)**, **JSON Career Knowledge Base**, and **PDF Export**.

---

## Architecture: Exactly Three AI Agents

1. **Parent Agent — Career Coordinator (`agents/parent_agent.py`)**
   - Validates the student profile and matches it against the Career Knowledge Base.
   - Splits the task between Child Agent 1 and Child Agent 2.
   - Monitors progress, provides supervisory guidance, resolves gaps, and synthesizes a validated **13-section personalized roadmap**.

2. **Child Agent 1 — Career & Skills Analyst (`agents/child_agent_1.py`)**
   - Analyzes student education, interests, existing skills, and target career.
   - Recommends primary & alternative careers, required technical/soft skills, and verified resources.
   - Shares findings with Child Agent 2 and improves its report using peer feedback.

3. **Child Agent 2 — Career Planner & Reviewer (`agents/child_agent_2.py`)**
   - Independently evaluates the student profile and available study hours (`3`, `6`, or `12` months).
   - Reviews Child Agent 1's analysis to spot missing skills or unrealistic pacing.
   - Performs priority-based skill gap analysis, builds a realistic month-wise roadmap, and proposes practical portfolio projects.

---

## Project Structure

```text
.
├── app.py                        # 7-tab Streamlit Dashboard + PDF Download
├── orchestrator.py               # 7-step Parent-Child workflow & message bus
├── models.py                     # StudentProfile validation & 13-section roadmap validator
├── agents/
│   ├── __init__.py
│   ├── base.py                   # LLMClient (Gemini / OpenAI / Demo), LLMError, AgentStatus
│   ├── parent_agent.py           # Career Coordinator
│   ├── child_agent_1.py          # Career & Skills Analyst
│   └── child_agent_2.py          # Career Planner & Reviewer
├── knowledge_base/
│   ├── __init__.py
│   ├── careers.json              # 8 structured career profiles & verified resource URLs
│   └── loader.py                 # CareerKnowledgeBase query helper
├── utils/
│   ├── __init__.py
│   └── pdf_exporter.py           # FPDF2 13-section PDF report generator
├── tests/
│   └── test_career_advisor.py    # Pytest suite (agents, collaboration, PDF, Streamlit)
├── .env.example
├── .gitignore                    # Excludes .env, .venv/, __pycache__/
├── requirements.txt
└── README.md
```

---

## Setup & Running

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure `.env`:**
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash
   ```

3. **Launch Streamlit Dashboard:**
   ```bash
   streamlit run app.py
   ```

4. **Run Pytest Suite:**
   ```bash
   pytest -v
   ```
