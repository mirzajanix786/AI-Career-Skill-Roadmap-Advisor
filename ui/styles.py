from __future__ import annotations

import streamlit as st


def inject_light_premium_styles() -> None:
    """Inject responsive, compact, Soft-3D Light Premium styles at 100% browser zoom."""
    st.html(
        """
        <style>
        /* 1. Responsive Foundation (100% zoom, zero horizontal overflow) */
        *, *::before, *::after {
            box-sizing: border-box;
        }
        html, body, [data-testid="stAppViewContainer"] {
            overflow-x: hidden;
            max-width: 100vw;
        }
        .main .block-container {
            max-width: 1260px !important;
            width: 100% !important;
            margin: 0 auto !important;
            padding: 0.7rem 1.25rem 1.75rem 1.25rem !important;
        }

        /* Compact Sidebar for 1366x768 */
        [data-testid="stSidebar"] {
            min-width: 220px !important;
            max-width: 245px !important;
            box-shadow: 2px 0 14px rgba(37, 50, 71, 0.04);
        }
        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding: 0.85rem 0.75rem 1.25rem 0.75rem !important;
        }

        /* Responsive Clamp Typography */
        h1 { font-size: clamp(1.35rem, 2vw, 1.75rem) !important; letter-spacing: -0.02em; }
        h2 { font-size: clamp(1.1rem, 1.5vw, 1.35rem) !important; }
        h3 { font-size: clamp(1rem, 1.2vw, 1.15rem) !important; }
        h4 { font-size: clamp(0.9rem, 1vw, 1rem) !important; margin-bottom: 0.25rem !important; }

        /* Compact Vertical Rhythm */
        [data-testid="stVerticalBlock"] {
            gap: 0.6rem;
        }

        /* 2. Soft 3D Card System */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: linear-gradient(180deg, #FFFFFF 0%, #FCFBF8 100%);
            border: 1px solid #E8E5DD !important;
            border-radius: 12px !important;
            box-shadow:
                0 4px 16px rgba(37, 50, 71, 0.05),
                0 1px 3px rgba(37, 50, 71, 0.03),
                inset 0 1px 0 rgba(255, 255, 255, 0.9);
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
        }
        [data-testid="stVerticalBlockBorderWrapper"]:hover {
            transform: translateY(-1px);
            box-shadow:
                0 8px 22px rgba(37, 50, 71, 0.08),
                0 2px 5px rgba(185, 154, 91, 0.10);
            border-color: #DCD6C8 !important;
        }

        /* Metric 3D Cards */
        [data-testid="stMetric"] {
            background: linear-gradient(180deg, #FFFFFF 0%, #F9F7F1 100%);
            border: 1px solid #E8E5DD !important;
            border-radius: 12px !important;
            padding: 0.7rem 0.9rem !important;
            box-shadow: 0 4px 12px rgba(37, 50, 71, 0.04);
        }

        /* Compact Form Inputs & Multi-select Tags */
        [data-testid="stTextInput"] input,
        [data-testid="stNumberInput"] input,
        [data-testid="stSelectbox"] > div > div {
            min-height: 36px;
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px !important;
            transition: transform 0.14s ease, box-shadow 0.14s ease !important;
        }
        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-1px);
            box-shadow: 0 4px 12px rgba(37, 50, 71, 0.12);
        }

        /* 3. Premium 3D Hero Section */
        .lp-hero {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.25rem;
            padding: 0.9rem 1.25rem;
            border-radius: 14px;
            background: linear-gradient(135deg, #FFFFFF 0%, #F7F4EC 55%, #F2EDE0 100%);
            border: 1px solid #E4DEC9;
            box-shadow:
                0 10px 28px rgba(37, 50, 71, 0.07),
                inset 0 1px 0 rgba(255, 255, 255, 0.95);
            margin-bottom: 0.4rem;
            perspective: 900px;
        }
        .lp-hero-left {
            flex: 1 1 auto;
            min-width: 0;
        }
        .lp-hero-eyebrow {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.72rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #8C6D32;
            background: rgba(185, 154, 91, 0.14);
            border: 1px solid rgba(185, 154, 91, 0.35);
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
            margin-bottom: 0.35rem;
        }
        .lp-hero-title {
            font-size: clamp(1.2rem, 1.8vw, 1.55rem);
            font-weight: 700;
            color: #253247;
            margin: 0 0 0.2rem 0;
            line-height: 1.2;
        }
        .lp-hero-sub {
            font-size: 0.86rem;
            color: #5C5C5C;
            margin: 0 0 0.45rem 0;
            line-height: 1.4;
        }
        .lp-hero-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            align-items: center;
            font-size: 0.78rem;
            color: #253247;
        }
        .lp-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.3rem;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            background: #FFFFFF;
            border: 1px solid #E4DEC9;
            font-weight: 500;
            box-shadow: 0 1px 3px rgba(37, 50, 71, 0.05);
        }
        .lp-hero-3d {
            flex: 0 0 auto;
            width: 170px;
            height: 104px;
            display: flex;
            align-items: center;
            justify-content: center;
            transform: rotateY(-8deg) rotateX(4deg);
            transition: transform 0.35s ease;
        }
        .lp-hero:hover .lp-hero-3d {
            transform: rotateY(-2deg) rotateX(1deg) translateY(-2px);
        }

        /* Hierarchy & Timeline Connectors */
        .lp-hierarchy-wrap {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 0.5rem;
            padding: 0.5rem 0;
        }
        .lp-node-card {
            background: linear-gradient(180deg, #FFFFFF 0%, #F8F6F0 100%);
            border: 1px solid #E4DEC9;
            border-radius: 12px;
            padding: 0.6rem 0.9rem;
            box-shadow: 0 4px 12px rgba(37, 50, 71, 0.06);
            text-align: center;
        }
        .lp-node-parent {
            border-top: 3px solid #B99A5B;
            min-width: 240px;
        }
        .lp-node-child {
            border-top: 3px solid #253247;
            flex: 1 1 200px;
        }
        .lp-children-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.75rem;
            width: 100%;
            justify-content: center;
        }
        .lp-timeline-strip {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            padding: 0.4rem 0;
        }
        .lp-timeline-node {
            flex: 1 1 135px;
            background: linear-gradient(180deg, #FFFFFF 0%, #F9F7F1 100%);
            border: 1px solid #E4DEC9;
            border-left: 3px solid #B99A5B;
            border-radius: 10px;
            padding: 0.5rem 0.65rem;
            box-shadow: 0 2px 8px rgba(37, 50, 71, 0.04);
        }

        /* Reduced Motion Accessibility */
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                transition: none !important;
                animation: none !important;
                transform: none !important;
            }
        }

        /* Responsive Breakpoints (Tablet & Mobile) */
        @media (max-width: 1024px) {
            .main .block-container {
                padding: 0.6rem 0.9rem 1.5rem 0.9rem !important;
            }
            .lp-hero-3d {
                width: 135px;
                height: 88px;
            }
        }
        @media (max-width: 768px) {
            .lp-hero {
                flex-direction: column;
                align-items: flex-start;
                padding: 0.8rem 1rem;
            }
            .lp-hero-3d {
                display: none;
            }
        }
        </style>
        """
    )


def hero_3d_svg() -> str:
    """Lightweight, crisp Soft-3D SVG illustration (graduation cap + connected AI nodes)."""
    return """
    <svg viewBox="0 0 180 110" width="170" height="104" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="3D AI education illustration">
      <defs>
        <linearGradient id="capTop" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#2E405B"/>
          <stop offset="100%" stop-color="#1E293B"/>
        </linearGradient>
        <linearGradient id="goldAccent" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="#D4B776"/>
          <stop offset="100%" stop-color="#A88644"/>
        </linearGradient>
        <filter id="softShadow" x="-15%" y="-15%" width="130%" height="140%">
          <feDropShadow dx="0" dy="6" stdDeviation="4" flood-color="#253247" flood-opacity="0.16"/>
        </filter>
      </defs>
      <!-- Ambient soft 3D base plate -->
      <ellipse cx="90" cy="95" rx="64" ry="8" fill="#E8E1CF" opacity="0.7"/>
      <!-- Network connection lines -->
      <line x1="34" y1="34" x2="90" y2="52" stroke="#B99A5B" stroke-width="1.6" stroke-dasharray="3 3"/>
      <line x1="146" y1="30" x2="90" y2="52" stroke="#253247" stroke-width="1.6" stroke-dasharray="3 3" opacity="0.5"/>
      <line x1="40" y1="78" x2="90" y2="52" stroke="#253247" stroke-width="1.4" opacity="0.35"/>
      <line x1="142" y1="76" x2="90" y2="52" stroke="#B99A5B" stroke-width="1.4" opacity="0.6"/>
      <!-- Floating 3D skill nodes -->
      <circle cx="34" cy="34" r="9" fill="#FFFFFF" stroke="#B99A5B" stroke-width="2" filter="url(#softShadow)"/>
      <circle cx="34" cy="34" r="3.5" fill="#B99A5B"/>
      <circle cx="146" cy="30" r="10" fill="#FFFFFF" stroke="#253247" stroke-width="2" filter="url(#softShadow)"/>
      <circle cx="146" cy="30" r="4" fill="#253247"/>
      <circle cx="40" cy="78" r="7" fill="#FFFFFF" stroke="#253247" stroke-width="1.8" filter="url(#softShadow)"/>
      <circle cx="142" cy="76" r="8" fill="#FFFFFF" stroke="#B99A5B" stroke-width="1.8" filter="url(#softShadow)"/>
      <!-- 3D Graduation Cap -->
      <g filter="url(#softShadow)">
        <path d="M62 56 L62 71 C62 77 118 77 118 71 L118 56 Z" fill="#253247"/>
        <polygon points="90,26 138,46 90,66 42,46" fill="url(#capTop)" stroke="#B99A5B" stroke-width="1.2"/>
        <circle cx="90" cy="46" r="3.5" fill="url(#goldAccent)"/>
        <path d="M90 46 L124 55 L124 72" fill="none" stroke="url(#goldAccent)" stroke-width="2" stroke-linecap="round"/>
        <circle cx="124" cy="74" r="3.2" fill="url(#goldAccent)"/>
      </g>
    </svg>
    """
