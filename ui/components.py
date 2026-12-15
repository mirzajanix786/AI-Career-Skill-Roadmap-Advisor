from __future__ import annotations

import html
from typing import Any, Dict, List

import streamlit as st

from agents import AgentMessage, AgentStatus
from orchestrator import CareerWorkflowResult
from utils import generate_roadmap_pdf
from .styles import hero_3d_svg

STATUS_BADGES: Dict[str, str] = {
    AgentStatus.IDLE: ":gray-badge[:material/hourglass_empty: Idle]",
    AgentStatus.WORKING: ":blue-badge[:material/sync: Working]",
    AgentStatus.COLLABORATING: ":violet-badge[:material/forum: Collaborating]",
    AgentStatus.REVIEWING: ":orange-badge[:material/fact_check: Reviewing]",
    AgentStatus.COMPLETED: ":green-badge[:material/check_circle: Completed]",
    AgentStatus.ERROR: ":red-badge[:material/error: Error]",
}

GAP_BADGES: Dict[str, str] = {
    "Low": ":green-badge[Low Gap]",
    "Medium": ":orange-badge[Medium Gap]",
    "High": ":red-badge[High Gap]",
}


def render_header(active_provider: str, model_name: str, result: CareerWorkflowResult | None) -> None:
    """Render a compact Soft-3D Light Premium Hero section."""
    provider_text = {
        "gemini": f"Gemini Live ({html.escape(model_name)})",
        "openai": "OpenAI Live",
        "demo": "Demo Mode (Offline KB)",
    }.get(active_provider, "Auto Provider")

    report_pill = ""
    if result is not None:
        student_name = html.escape(result.profile.student_name.strip() or "Student")
        target = html.escape(result.profile.target_career)
        report_pill = (
            f'<span class="lp-pill">Active Report: <strong>{student_name}</strong> · '
            f'{target} (<code>{html.escape(result.run_id)}</code>)</span>'
        )

    st.html(
        f"""
        <div class="lp-hero">
          <div class="lp-hero-left">
            <div class="lp-hero-eyebrow">3-Agent Hierarchical AI Platform</div>
            <h1 class="lp-hero-title">AI Career &amp; Skill Roadmap Advisor</h1>
            <p class="lp-hero-sub">
              Personalized career matching, skill-gap analysis, and realistic month-wise roadmaps.
            </p>
            <div class="lp-hero-meta">
              <span class="lp-pill">Provider: <strong>{provider_text}</strong></span>
              {report_pill}
            </div>
          </div>
          <div class="lp-hero-3d">{hero_3d_svg()}</div>
        </div>
        """
    )


def render_agent_status_cards(snapshots: Dict[str, Dict[str, str]]) -> None:
    """Render compact status cards for Parent Agent, Child Agent 1, and Child Agent 2."""
    icons = {
        "Parent Agent": ":material/supervisor_account:",
        "Child Agent 1": ":material/psychology:",
        "Child Agent 2": ":material/engineering:",
    }
    cols = st.columns(3)
    for col, agent_name in zip(cols, ["Parent Agent", "Child Agent 1", "Child Agent 2"]):
        info = snapshots[agent_name]
        badge = STATUS_BADGES.get(info["status"], STATUS_BADGES[AgentStatus.IDLE])
        with col:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{icons[agent_name]} {agent_name}**")
                st.caption(info["role"])
                st.markdown(badge)
                st.caption(info["activity"])


def render_message_list(messages: List[AgentMessage], empty_text: str) -> None:
    """Render chronological agent-to-agent messages cleanly."""
    if not messages:
        st.info(empty_text, icon=":material/info:")
        return
    for idx, msg in enumerate(messages, start=1):
        with st.container(border=True):
            top = st.columns([3, 2, 1], vertical_alignment="center")
            with top[0]:
                st.markdown(f"**{idx}. {msg.sender}** :material/arrow_forward: **{msg.receiver}**")
            with top[1]:
                st.markdown(f":blue-badge[{msg.message_type}]")
            with top[2]:
                st.caption(f":material/schedule: {msg.timestamp}")
            st.markdown(msg.content)


def render_student_dashboard(result: CareerWorkflowResult | None) -> None:
    """Render the Student Dashboard overview (no fabricated progress percentages)."""
    if result is None:
        with st.container(border=True):
            st.subheader("Welcome to your Career & Skill Roadmap Workspace", icon=":material/waving_hand:")
            st.markdown(
                "Complete your **Student Profile** to let the 3-agent system analyze your background, "
                "identify skill gaps, and build a realistic month-wise roadmap."
            )
            if st.button("Go to Student Profile", type="primary", icon=":material/edit_note:"):
                st.session_state.active_nav = "Student Profile"
                st.rerun()
        return

    roadmap = result.final_roadmap
    profile = result.profile
    student_name = profile.student_name.strip() or "Student"
    gaps = roadmap.get("skill_gap_analysis", [])
    high_gaps = [g["skill"] for g in gaps if isinstance(g, dict) and g.get("gap_level") == "High"]
    med_gaps = [g["skill"] for g in gaps if isinstance(g, dict) and g.get("gap_level") == "Medium"]
    months = roadmap.get("month_wise_roadmap", [])

    with st.container(border=True):
        dash_l, dash_r = st.columns([3, 1], vertical_alignment="center")
        with dash_l:
            st.subheader(f"Welcome back, {student_name}", icon=":material/waving_hand:")
            st.markdown(
                f"Your recommended career path is **{roadmap['recommended_career']}**. "
                f"{roadmap['student_profile_summary']}"
            )
        with dash_r:
            safe_slug = (profile.student_name.strip() or "student").lower().replace(" ", "_")
            career_slug = profile.target_career.lower().replace(" ", "_").replace("/", "_")
            st.download_button(
                "Download PDF Report",
                data=lambda r=roadmap, p=profile: generate_roadmap_pdf(r, p),
                file_name=f"{safe_slug}_{career_slug}_roadmap.pdf",
                mime="application/pdf",
                type="primary",
                icon=":material/picture_as_pdf:",
                on_click="ignore",
                width="stretch",
                key=f"download_pdf_dashboard_{result.run_id}",
            )
            if st.button("View Full Roadmap", icon=":material/map:", width="stretch", key=f"goto_roadmap_{result.run_id}"):
                st.session_state.active_nav = "Personalized Roadmap"
                st.rerun()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Target Career", roadmap["recommended_career"], border=True, height="stretch")
    k2.metric("Current Skill Level", profile.overall_proficiency(), border=True, height="stretch")
    k3.metric("Learning Duration", f"{profile.duration_months} Months", border=True, height="stretch")
    k4.metric("Available Study Hours", f"{profile.total_available_hours()} hrs", border=True, height="stretch")

    c_left, c_right = st.columns(2)
    with c_left:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/track_changes: Priority Skills to Learn")
            st.caption(f"{len(high_gaps)} High-gap skills · {len(med_gaps)} Medium-gap skills")
            for item in roadmap.get("priority_learning_path", [])[:5]:
                st.markdown(f"- {item}")
    with c_right:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/flag: Upcoming Learning Goals")
            st.caption(f"{len(months)} monthly milestones · {len(roadmap.get('practical_projects', []))} portfolio projects")
            for m in months[:3]:
                if isinstance(m, dict):
                    st.markdown(f"- **{m.get('month', '')}:** {m.get('focus', '')}")

    if months:
        nodes_html = "".join(
            f'<div class="lp-timeline-node">'
            f'<div style="font-size:0.74rem;font-weight:700;color:#8C6D32;">{html.escape(str(m.get("month", "")))}</div>'
            f'<div style="font-size:0.8rem;font-weight:600;color:#253247;margin:2px 0;">{html.escape(str(m.get("focus", ""))[:46])}</div>'
            f'<div style="font-size:0.72rem;color:#737373;">~{html.escape(str(m.get("estimated_hours", "")))} hrs</div>'
            f"</div>"
            for m in months[:6]
            if isinstance(m, dict)
        )
        st.html(
            f"""
            <div style="margin-top:0.3rem;">
              <div style="font-size:0.85rem;font-weight:600;color:#253247;margin-bottom:0.25rem;">
                Career Journey Milestone Path
              </div>
              <div class="lp-timeline-strip">{nodes_html}</div>
            </div>
            """
        )


def render_career_recommendations(result: CareerWorkflowResult | None) -> None:
    """Render primary and alternative career recommendations."""
    if result is None:
        st.info("Submit your Student Profile first to view Career Recommendations.", icon=":material/lightbulb:")
        return

    roadmap = result.final_roadmap
    gaps = roadmap.get("skill_gap_analysis", [])
    existing = [
        f"{g['skill']} ({g.get('current_proficiency', '')})"
        for g in gaps
        if isinstance(g, dict) and g.get("current_proficiency") in ("Beginner", "Intermediate", "Advanced", "Expert")
    ]
    major_gaps = [g["skill"] for g in gaps if isinstance(g, dict) and g.get("gap_level") == "High"]

    with st.container(border=True):
        st.markdown(f"### :material/work: Primary Recommended Career: :blue[{roadmap['recommended_career']}]")
        st.markdown(roadmap["why_this_career_matches"])

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/check_circle: Relevant Existing & Transferable Skills")
            if existing:
                for item in existing:
                    st.markdown(f"- {item}")
            else:
                st.caption("No existing technical skills matched directly; roadmap starts from fundamentals.")
    with c2:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/priority_high: Major Skill Gaps to Close")
            for item in major_gaps[:6]:
                st.markdown(f"- {item}")

    st.markdown("#### :material/alt_route: Alternative Career Options")
    alts = roadmap.get("alternative_career_options", [])
    alt_cols = st.columns(max(1, len(alts)))
    for col, alt in zip(alt_cols, alts):
        with col:
            with st.container(border=True, height="stretch"):
                if isinstance(alt, dict):
                    st.markdown(f"**{alt.get('career', '')}**")
                    st.markdown(alt.get("reason", ""))
                else:
                    st.markdown(str(alt))


def render_skill_gap_analysis(result: CareerWorkflowResult | None) -> None:
    """Render categorized skills, gap severity legend, and readable skill-gap table."""
    if result is None:
        st.info("Submit your Student Profile first to view Skill Gap Analysis.", icon=":material/lightbulb:")
        return

    roadmap = result.final_roadmap
    req = roadmap["required_skills"]

    c_tech, c_soft = st.columns(2)
    with c_tech:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/code: Required Technical Skills")
            cat_tech = req.get("categorized_technical", {})
            if cat_tech:
                for cat, items in cat_tech.items():
                    st.markdown(f"**{cat}:** {', '.join(items)}")
            else:
                for s in req.get("technical", []):
                    st.markdown(f"- {s}")
    with c_soft:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/handshake: Soft & Transferable Skills")
            for s in req.get("soft", []):
                st.markdown(f"- {s}")
            if req.get("transferable_skills"):
                st.markdown("**Transferable Cross-Interest Skills:**")
                for ts in req["transferable_skills"]:
                    st.markdown(f"- {ts}")

    st.markdown("#### :material/analytics: Skill Gap Breakdown")
    st.markdown(f"**Legend:** {GAP_BADGES['Low']} · {GAP_BADGES['Medium']} · {GAP_BADGES['High']}")

    display_gaps = [
        {
            "Skill": g.get("skill", ""),
            "Category": g.get("category", ""),
            "Current": g.get("current_proficiency", g.get("current_level", "")),
            "Required": g.get("required_proficiency", g.get("target_level", "")),
            "Gap": g.get("gap_level", g.get("priority", "")),
            "Recommended Action": g.get("recommended_action", g.get("gap_note", "")),
        }
        for g in roadmap["skill_gap_analysis"]
        if isinstance(g, dict)
    ]
    st.dataframe(
        display_gaps,
        width="stretch",
        hide_index=True,
        alt="Skill gap analysis table comparing current and required proficiency levels",
    )

    with st.container(border=True):
        st.markdown("#### :material/format_list_numbered: Priority-wise Learning Path")
        for idx, item in enumerate(roadmap["priority_learning_path"], start=1):
            st.markdown(f"{idx}. {item}")


def render_agent_collaboration(result: CareerWorkflowResult | None) -> None:
    """Render 3-Agent Hierarchy Diagram, Contributions, and Communication Log."""
    if result is None:
        st.info("Submit your Student Profile first to inspect Agent Contributions & Communication.", icon=":material/lightbulb:")
        return

    snaps = result.agent_snapshots
    st.html(
        f"""
        <div class="lp-hierarchy-wrap">
          <div class="lp-node-card lp-node-parent">
            <div style="font-weight:700;color:#253247;">Parent Agent · Career Coordinator</div>
            <div style="font-size:0.78rem;color:#737373;">Status: {html.escape(snaps['Parent Agent']['status'])} · {html.escape(snaps['Parent Agent']['activity'])}</div>
          </div>
          <div style="font-size:0.78rem;color:#8C6D32;font-weight:600;">↓ Delegates &amp; Supervises ↓</div>
          <div class="lp-children-row">
            <div class="lp-node-card lp-node-child">
              <div style="font-weight:700;color:#253247;">Child Agent 1 · Career &amp; Skills Analyst</div>
              <div style="font-size:0.78rem;color:#737373;">Status: {html.escape(snaps['Child Agent 1']['status'])} · {html.escape(snaps['Child Agent 1']['activity'])}</div>
            </div>
            <div class="lp-node-card lp-node-child">
              <div style="font-weight:700;color:#253247;">Child Agent 2 · Career Planner &amp; Reviewer</div>
              <div style="font-size:0.78rem;color:#737373;">Status: {html.escape(snaps['Child Agent 2']['status'])} · {html.escape(snaps['Child Agent 2']['activity'])}</div>
            </div>
          </div>
        </div>
        """
    )

    st.markdown("#### :material/diversity_3: Individual Agent Contributions")
    c_p, c_1, c_2 = st.columns(3)
    with c_p:
        with st.container(border=True, height="stretch"):
            st.markdown("**Parent Agent** · Career Coordinator")
            st.markdown("*Profile Assessment:*")
            st.markdown(result.profile_assessment)
            st.markdown("*Supervisory Guidance:*")
            st.markdown(result.parent_guidance)
    with c_1:
        with st.container(border=True, height="stretch"):
            st.markdown("**Child Agent 1** · Career & Skills Analyst")
            st.markdown("*Initial Analysis:*")
            st.markdown(result.child_1_initial_report)
            st.markdown("*Improved Report (After Peer Feedback):*")
            st.markdown(result.child_1_improved_report)
    with c_2:
        with st.container(border=True, height="stretch"):
            st.markdown("**Child Agent 2** · Career Planner & Reviewer")
            st.markdown("*Peer Feedback to Child Agent 1:*")
            st.markdown(result.peer_feedback)
            st.markdown("*Roadmap Proposal:*")
            st.markdown(result.child_2_roadmap_proposal)

    st.markdown("#### :material/forum: Inter-Agent Communication Log")
    render_message_list(result.messages, "No agent messages recorded.")


def render_personalized_roadmap(result: CareerWorkflowResult | None) -> None:
    """Render month-wise roadmap, practical projects, portfolio/CV/interview guidance, and explicit PDF button."""
    if result is None:
        st.info("Submit your Student Profile first to view your Personalized Roadmap.", icon=":material/lightbulb:")
        return

    roadmap = result.final_roadmap
    safe_slug = (result.profile.student_name.strip() or "student").lower().replace(" ", "_")
    career_slug = result.profile.target_career.lower().replace(" ", "_").replace("/", "_")

    top_l, top_r = st.columns([3, 1], vertical_alignment="center")
    with top_l:
        st.caption(
            f"Schedule: {result.profile.schedule_summary()} — Project hours are included inside monthly allocations."
        )
    with top_r:
        st.download_button(
            "Download PDF Report",
            data=lambda r=roadmap, p=result.profile: generate_roadmap_pdf(r, p),
            file_name=f"{safe_slug}_{career_slug}_roadmap.pdf",
            mime="application/pdf",
            type="primary",
            icon=":material/picture_as_pdf:",
            on_click="ignore",
            width="stretch",
            key=f"download_pdf_{result.run_id}",
        )

    st.markdown("#### :material/calendar_month: Month-wise Learning Roadmap")
    for idx, m in enumerate(roadmap["month_wise_roadmap"]):
        if not isinstance(m, dict):
            continue
        with st.expander(
            f"{m.get('month', '')} — {m.get('focus', '')} (~{m.get('estimated_hours', '')} hrs)",
            expanded=(idx < 2),
        ):
            st.markdown(f"**Topics:** {', '.join(m.get('topics', []))}")
            if m.get("practical_exercises"):
                st.markdown(f"**Practical Exercises:** {', '.join(m['practical_exercises'])}")
            if m.get("mini_project"):
                st.markdown(f"**Mini Project:** {m['mini_project']}")
            st.markdown(f"**Expected Deliverable / Milestone:** {m.get('milestone', '')}")
            if m.get("completion_criteria"):
                st.caption(f"Completion Criteria: {m['completion_criteria']}")

    st.markdown("#### :material/build: Practical Portfolio Projects")
    projects = roadmap.get("practical_projects", [])
    proj_cols = st.columns(min(3, max(1, len(projects))))
    for col, proj in zip(proj_cols, projects):
        with col:
            with st.container(border=True, height="stretch"):
                if isinstance(proj, dict):
                    st.markdown(f"**{proj.get('title', '')}**")
                    st.caption(f"{proj.get('difficulty', 'Intermediate')} · ~{proj.get('estimated_hours', 24)} hrs (in schedule)")
                    if proj.get("problem_statement"):
                        st.markdown(f"*Problem:* {proj['problem_statement']}")
                    st.markdown(proj.get("objective", proj.get("description", "")))
                    st.caption(f"Technologies: {', '.join(proj.get('technologies', proj.get('skills', [])))}")

    c_port, c_cv = st.columns(2)
    with c_port:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/folder_special: Portfolio & GitHub Guidance")
            st.markdown(roadmap["portfolio_github_guidance"])
    with c_cv:
        with st.container(border=True, height="stretch"):
            st.markdown("#### :material/description: CV & Interview Preparation")
            st.markdown(roadmap["cv_interview_preparation"])

    with st.container(border=True):
        st.markdown("#### :material/arrow_forward: Immediate Next Steps")
        for idx, step in enumerate(roadmap["next_steps"], start=1):
            st.markdown(f"{idx}. {step}")


def render_learning_resources(result: CareerWorkflowResult | None) -> None:
    """Render verified learning resources and recommended search phrases."""
    if result is None:
        st.info("Submit your Student Profile first to view Learning Resources.", icon=":material/lightbulb:")
        return

    res_block = result.final_roadmap["learning_resources"]
    st.markdown("#### :material/verified: Verified Learning Resources")
    st.caption("Official documentation and established free learning platforms from the Career Knowledge Base.")

    verified = res_block.get("verified_resources", [])
    cols = st.columns(2)
    for idx, r in enumerate(verified):
        if not isinstance(r, dict):
            continue
        with cols[idx % 2]:
            with st.container(border=True, height="stretch"):
                st.markdown(f"**{r.get('title', '')}**")
                st.caption(f"{r.get('source', '')} · :green-badge[{r.get('type', 'Free')}]")
                st.link_button("Open Resource", url=r.get("url", ""), icon=":material/open_in_new:")

    ai_sug = res_block.get("ai_suggested_topics", [])
    if ai_sug:
        with st.container(border=True):
            st.markdown("#### :material/search: Recommended Study Search Phrases")
            for topic in ai_sug:
                st.markdown(f"- {topic}")
