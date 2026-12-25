"""Shared Berry Black / Shaded White / Lemon Green design system with full-bleed background image."""

from __future__ import annotations

import base64
from pathlib import Path
import streamlit as st

BG_IMAGE_PATH = Path(__file__).resolve().parents[1] / "assets" / "bg.png"


@st.cache_data(show_spinner=False)
def _load_bg_base64(path_str: str) -> str:
    path = Path(path_str)
    if not path.exists():
        return ""
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _build_css(bg_b64: str) -> str:
    if bg_b64:
        app_bg = (
            f'background-image: linear-gradient(rgba(12, 7, 17, 0.38), rgba(12, 7, 17, 0.50)), '
            f'url("data:image/png;base64,{bg_b64}");'
            "background-size: cover;"
            "background-position: center;"
            "background-attachment: fixed;"
            "background-repeat: no-repeat;"
        )
    else:
        app_bg = (
            "background-color: #110B17;"
            "background-image: radial-gradient(rgba(230, 227, 234, 0.085) 1px, transparent 1px);"
            "background-size: 18px 18px;"
        )

    return f"""
<style>
    /* Full-bleed Berry Black + Lemon Green photographic/abstract backdrop */
    .stApp {{
        background-color: #110B17;
        {app_bg}
    }}

    /* Make main header bar transparent so backdrop flows smoothly */
    header[data-testid="stHeader"] {{
        background: rgba(12, 7, 17, 0.28);
        backdrop-filter: blur(8px);
    }}

    .block-container {{
        padding-top: 1.6rem;
        padding-bottom: 2.5rem;
        max-width: 1380px;
    }}

    /* Glassmorphic sidebar */
    [data-testid="stSidebar"] {{
        background: rgba(12, 7, 17, 0.78);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border-right: 1px solid rgba(230, 227, 234, 0.14);
    }}
    [data-testid="stSidebarNavLink"] {{
        border-radius: 8px;
        margin: 2px 8px;
        padding: 0.45rem 0.7rem;
        color: #DAD5DF !important;
        transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease;
        border: 1px solid transparent;
    }}
    [data-testid="stSidebarNavLink"]:hover {{
        background: rgba(200, 241, 53, 0.12);
        color: #C8F135 !important;
        border-color: rgba(200, 241, 53, 0.30);
    }}
    [data-testid="stSidebarNavLink"][aria-current="page"] {{
        background: rgba(200, 241, 53, 0.16);
        color: #C8F135 !important;
        border-color: rgba(200, 241, 53, 0.48);
        font-weight: 600;
    }}

    /* Glass header banner */
    .n100-header {{
        background: linear-gradient(135deg, rgba(27, 18, 36, 0.78) 0%, rgba(14, 9, 20, 0.84) 100%);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(200, 241, 53, 0.28);
        border-radius: 14px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 34px rgba(0, 0, 0, 0.42);
    }}
    .n100-title {{
        font-size: 1.8rem;
        font-weight: 700;
        color: #EAE7EE;
        margin: 0;
        letter-spacing: -0.02em;
    }}
    .n100-subtitle {{
        font-size: 0.93rem;
        color: #BDB5C6;
        margin: 0.3rem 0 0.75rem 0;
    }}
    .n100-badges {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }}
    .n100-badge {{
        display: inline-flex;
        align-items: center;
        font-size: 0.72rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        border: 1px solid transparent;
    }}
    .badge-blue, .badge-green {{
        background: rgba(200, 241, 53, 0.16);
        color: #C8F135;
        border-color: rgba(200, 241, 53, 0.42);
    }}
    .badge-amber {{
        background: rgba(245, 194, 66, 0.14);
        color: #F6D265;
        border-color: rgba(245, 194, 66, 0.38);
    }}
    .badge-slate {{
        background: rgba(230, 227, 234, 0.10);
        color: #E6E3EA;
        border-color: rgba(230, 227, 234, 0.24);
    }}

    /* Glass KPI cards */
    .n100-kpi {{
        background: rgba(24, 15, 33, 0.76);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(230, 227, 234, 0.16);
        border-radius: 12px;
        padding: 1rem 1.15rem;
        height: 100%;
        transition: border-color 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease;
    }}
    .n100-kpi:hover {{
        border-color: rgba(200, 241, 53, 0.60);
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(200, 241, 53, 0.10);
    }}
    .n100-kpi-label {{
        font-size: 0.76rem;
        font-weight: 600;
        color: #BDB5C6;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.35rem;
    }}
    .n100-kpi-value {{
        font-size: 1.72rem;
        font-weight: 700;
        color: #C8F135;
        line-height: 1.15;
    }}
    .n100-kpi-sub {{
        font-size: 0.76rem;
        color: #9A91A6;
        margin-top: 0.3rem;
    }}

    /* Section heading */
    .n100-section-title {{
        font-size: 1.03rem;
        font-weight: 600;
        color: #EAE7EE;
        margin: 0.95rem 0 0.55rem 0;
        padding-bottom: 0.35rem;
        border-bottom: 1px solid rgba(200, 241, 53, 0.25);
    }}

    /* Tables & tabs */
    [data-testid="stDataFrame"] {{
        border: 1px solid rgba(230, 227, 234, 0.16);
        border-radius: 10px;
        overflow: hidden;
    }}
    div[data-testid="stTabs"] button[role="tab"] {{
        font-weight: 500;
        color: #BDB5C6;
        padding: 0.5rem 0.95rem;
    }}
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
        color: #C8F135;
    }}

    /* Sidebar brand */
    .n100-sidebar-brand {{
        padding: 0.35rem 0.6rem 0.75rem 0.6rem;
        border-bottom: 1px solid rgba(200, 241, 53, 0.24);
        margin-bottom: 0.5rem;
    }}
    .n100-sidebar-brand h3 {{
        margin: 0;
        font-size: 1.05rem;
        font-weight: 700;
        color: #C8F135;
        letter-spacing: -0.01em;
    }}
    .n100-sidebar-brand p {{
        margin: 0.15rem 0 0 0;
        font-size: 0.74rem;
        color: #BDB5C6;
    }}

    footer {{visibility: hidden;}}
</style>
"""


def inject_theme() -> None:
    """Apply the Berry Black / Shaded White / Lemon Green theme with full-bleed background image."""
    bg_b64 = _load_bg_base64(str(BG_IMAGE_PATH))
    st.markdown(_build_css(bg_b64), unsafe_allow_html=True)
    with st.sidebar:
        st.markdown(
            """
            <div class="n100-sidebar-brand">
                <h3>Nifty 100 Analytics</h3>
                <p>Institutional Equity Suite • INR Crore</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def page_header(
    title: str,
    subtitle: str,
    badges: list[tuple[str, str]] | None = None,
) -> None:
    """Render a structured glass header card with optional status badges."""
    badge_html = ""
    if badges:
        items = "".join(
            f'<span class="n100-badge badge-{variant}">{text}</span>'
            for text, variant in badges
        )
        badge_html = f'<div class="n100-badges">{items}</div>'

    st.markdown(
        f"""
        <div class="n100-header">
            <h1 class="n100-title">{title}</h1>
            <p class="n100-subtitle">{subtitle}</p>
            {badge_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, subtext: str = "") -> None:
    """Render a styled glass KPI card inside a Streamlit column."""
    sub_html = f'<div class="n100-kpi-sub">{subtext}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="n100-kpi">
            <div class="n100-kpi-label">{label}</div>
            <div class="n100-kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_title(text: str) -> None:
    """Render a subtle Lemon Green underlined section heading."""
    st.markdown(f'<div class="n100-section-title">{text}</div>', unsafe_allow_html=True)
