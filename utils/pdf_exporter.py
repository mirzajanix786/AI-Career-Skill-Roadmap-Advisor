from __future__ import annotations

from typing import Any, Dict, List

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from models import StudentProfile


def _safe_text(text: str) -> str:
    """Normalize Unicode punctuation so FPDF built-in fonts render cleanly without encoding errors."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2192": "->",
        "\u2194": "<->",
        "\u2026": "...",
        "**": "",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def generate_roadmap_pdf(roadmap: Dict[str, Any], profile: StudentProfile) -> bytes:
    """
    Render the 13-section personalized career roadmap into a Landscape A4 PDF
    with full multi-line wrapped tables, proper cell padding, and clickable links.
    """
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_margins(12, 12, 12)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    student_label = profile.student_name.strip() or "Student"
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(pdf.epw, 9, _safe_text("AI Career & Skill Roadmap Report"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(
        pdf.epw,
        6,
        _safe_text(
            f"Prepared for: {student_label} | Target Career: {profile.target_career} | "
            f"Schedule: {profile.schedule_summary()} (Project hours included in monthly totals)"
        ),
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(3)

    def add_section(title: str, body_lines: List[str]) -> None:
        if pdf.get_y() > 178:
            pdf.add_page()
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_fill_color(230, 239, 249)
        pdf.cell(pdf.epw, 7.5, _safe_text(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        pdf.ln(1)
        pdf.set_font("Helvetica", "", 9.5)
        for line in body_lines:
            clean = _safe_text(line.strip())
            if clean:
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(pdf.epw, 5.2, clean, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.ln(2.5)

    add_section("1. Student Profile Summary", [str(roadmap.get("student_profile_summary", ""))])
    add_section("2. Recommended Career", [str(roadmap.get("recommended_career", ""))])

    alts = roadmap.get("alternative_career_options", [])
    alt_lines = [
        f"- {a.get('career', '')}: {a.get('reason', '')}" if isinstance(a, dict) else f"- {a}"
        for a in alts
    ]
    add_section("3. Alternative Career Options", alt_lines)
    add_section("4. Why This Career Matches & Realistic Outcomes", [str(roadmap.get("why_this_career_matches", ""))])

    req = roadmap.get("required_skills", {})
    req_lines: List[str] = []
    cat_tech = req.get("categorized_technical", {}) if isinstance(req, dict) else {}
    if cat_tech:
        for cat, items in cat_tech.items():
            req_lines.append(f"{cat}: {', '.join(items)}")
    else:
        req_lines.append(f"Technical Skills: {', '.join(req.get('technical', []))}")
    req_lines.append(f"Soft Skills: {', '.join(req.get('soft', []))}")
    if req.get("transferable_skills"):
        req_lines.append(f"Transferable Cross-Interest Skills: {', '.join(req['transferable_skills'])}")
    add_section("5. Required Skills", req_lines)

    # 6. Full Multi-Line Wrapped Table for Skill Gap Analysis (Landscape A4 epw ~273mm)
    def draw_gap_section_header(continued: bool = False) -> None:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_fill_color(230, 239, 249)
        label = "6. Skill Gap Analysis (Continued)" if continued else "6. Skill Gap Analysis"
        pdf.cell(pdf.epw, 7.5, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
        pdf.ln(1)

    col_widths = [54.0, 36.0, 32.0, 22.0, 18.0, pdf.epw - 162.0]
    headers = ["Skill", "Category", "Current", "Required", "Gap", "Recommended Action"]

    def draw_gap_table_header() -> None:
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_fill_color(240, 244, 248)
        for w, h in zip(col_widths, headers):
            pdf.cell(w, 7, h, border=1, fill=True)
        pdf.ln()

    draw_gap_section_header(continued=False)
    draw_gap_table_header()

    gaps = roadmap.get("skill_gap_analysis", [])
    line_h = 4.6
    pad_y = 2.0
    for g in gaps:
        if not isinstance(g, dict):
            continue
        row_vals = [
            _safe_text(str(g.get("skill", ""))),
            _safe_text(str(g.get("category", ""))),
            _safe_text(str(g.get("current_proficiency", g.get("current_level", "")))),
            _safe_text(str(g.get("required_proficiency", g.get("target_level", "")))),
            _safe_text(str(g.get("gap_level", g.get("priority", "")))),
            _safe_text(str(g.get("recommended_action", g.get("gap_note", "")))),
        ]
        pdf.set_font("Helvetica", "", 8.2)
        max_lines = 1
        for w, val in zip(col_widths, row_vals):
            wrapped = pdf.multi_cell(w - 2.0, line_h, val, dry_run=True, output="LINES")
            max_lines = max(max_lines, len(wrapped) if wrapped else 1)
        row_h = max_lines * line_h + pad_y

        if pdf.get_y() + row_h > pdf.page_break_trigger:
            pdf.add_page()
            draw_gap_section_header(continued=True)
            draw_gap_table_header()

        x_start = pdf.l_margin
        y_start = pdf.get_y()
        pdf.set_font("Helvetica", "", 8.2)
        for w, val in zip(col_widths, row_vals):
            pdf.rect(x_start, y_start, w, row_h)
            pdf.set_xy(x_start + 1.0, y_start + 1.0)
            pdf.multi_cell(w - 2.0, line_h, val)
            x_start += w
        pdf.set_xy(pdf.l_margin, y_start + row_h)
    pdf.ln(3)

    prio = roadmap.get("priority_learning_path", [])
    add_section("7. Priority-wise Learning Path", [f"{i}. {item}" for i, item in enumerate(prio, start=1)])

    # 8. Readable Month-wise Roadmap with separated objective, mini-project & milestone
    months = roadmap.get("month_wise_roadmap", [])
    month_lines: List[str] = [
        f"Note: Monthly hour allocations include guided study, practice, and that month's mini-project (Total budget: {profile.total_available_hours()} hrs)."
    ]
    for m in months:
        if isinstance(m, dict):
            month_lines.append(f"[{m.get('month', '')}] Objective: {m.get('focus', '')} (Est. {m.get('estimated_hours', '')} hrs)")
            month_lines.append(f"  Topics: {', '.join(m.get('topics', []))}")
            if m.get("mini_project"):
                month_lines.append(f"  Mini Project: {m['mini_project']}")
            month_lines.append(f"  Milestone: {m.get('milestone', '')}")
            if m.get("completion_criteria"):
                month_lines.append(f"  Completion Criteria: {m['completion_criteria']}")
            month_lines.append("")
    add_section("8. Month-wise Roadmap", month_lines)

    # 9. Detailed Practical Projects
    projects = roadmap.get("practical_projects", [])
    proj_lines: List[str] = []
    for p in projects:
        if isinstance(p, dict):
            proj_lines.append(
                f"- {p.get('title', '')} [{p.get('difficulty', 'Intermediate')}, ~{p.get('estimated_hours', 24)} hrs - included in monthly schedule]"
            )
            if p.get("problem_statement"):
                proj_lines.append(f"  Problem: {p['problem_statement']}")
            proj_lines.append(f"  Objective: {p.get('objective', p.get('description', ''))}")
            proj_lines.append(f"  Technologies: {', '.join(p.get('technologies', p.get('skills', [])))}")
            if p.get("steps"):
                proj_lines.append(f"  Steps: {' -> '.join(p['steps'])}")
            if p.get("expected_result"):
                proj_lines.append(f"  Expected Output: {p['expected_result']}")
            if p.get("github_value"):
                proj_lines.append(f"  GitHub Value: {p['github_value']}")
    add_section("9. Practical Projects", proj_lines)

    # 10. Clickable Verified Learning Resources + Search Topics
    if pdf.get_y() > 165:
        pdf.add_page()
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_fill_color(230, 239, 249)
    pdf.cell(pdf.epw, 7.5, _safe_text("10. Learning Resources"), new_x=XPos.LMARGIN, new_y=YPos.NEXT, fill=True)
    pdf.ln(1)
    res = roadmap.get("learning_resources", {})
    verified = res.get("verified_resources", []) if isinstance(res, dict) else []
    ai_sug = res.get("ai_suggested_topics", []) if isinstance(res, dict) else []

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(pdf.epw, 6, "Verified Free Learning Resources (Clickable Links):", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("Helvetica", "", 9)
    for r in verified:
        if isinstance(r, dict):
            url = str(r.get("url", ""))
            label = _safe_text(f"- {r.get('title', '')} ({r.get('type', '')}) - {url}")
            pdf.set_text_color(15, 76, 156)
            pdf.cell(pdf.epw, 5.5, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT, link=url)
    pdf.set_text_color(0, 0, 0)
    if ai_sug:
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.cell(pdf.epw, 6, "Recommended Study Search Phrases:", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9)
        for t in ai_sug:
            pdf.multi_cell(pdf.epw, 5.2, _safe_text(f"- {t}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2.5)

    add_section("11. Portfolio and GitHub Guidance", [str(roadmap.get("portfolio_github_guidance", ""))])
    add_section("12. CV and Interview Preparation", [str(roadmap.get("cv_interview_preparation", ""))])

    steps = roadmap.get("next_steps", [])
    add_section("13. Next Steps", [f"{i}. {s}" for i, s in enumerate(steps, start=1)])

    output = pdf.output()
    return bytes(output) if isinstance(output, (bytes, bytearray)) else output.encode("latin-1")
