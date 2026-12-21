"""
Image generator for the LinkedIn post pipeline.

Renders one of 6 distinct, polished visual templates (different aspect ratios,
layouts, typography, and color themes) directly with matplotlib so every post
looks genuinely fresh instead of repeating the same card every day.

Templates:
  - infographic_vertical : Classic tall multi-section explainer (10 x 14.8)
  - pipeline_blueprint   : Dark-mode landscape architecture blueprint (12 x 7.2)
  - myth_vs_reality      : Bold split-screen comparison with VS badge (11.5 x 8.2)
  - numbered_playbook    : Warm editorial cheat sheet with 01-04 rows (10 x 12.2)
  - bento_grid           : Modern square bento-box dashboard (11 x 11)
  - spotlight_card       : Minimalist dark executive takeaway card (10.8 x 10.8)

Public entry points:
  get_image_for_post(post_data, output_path="post_image.png") -> bool
  get_images_for_post(post_data, primary_path="post_image.png",
                      secondary_path="post_image_2.png") -> list[str]
"""
from __future__ import annotations

import os
import textwrap
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from image_icons import draw_icon

# ── Templates & palettes ──────────────────────────────────────────────────────

VISUAL_TEMPLATES = [
    "infographic_vertical",
    "pipeline_blueprint",
    "myth_vs_reality",
    "numbered_playbook",
    "bento_grid",
    "spotlight_card",
]

DOMAIN_ACCENTS = {
    "databricks": {"primary": "#FF3621", "secondary": "#1B3139", "soft": "#FFF0EE"},
    "aws":        {"primary": "#FF9900", "secondary": "#232F3E", "soft": "#FFF7E6"},
    "pyspark":    {"primary": "#E25A1C", "secondary": "#1B3139", "soft": "#FFF1EB"},
    "sql":        {"primary": "#2B6CB0", "secondary": "#1A365D", "soft": "#EBF4FF"},
}

THEME_VARIANTS = {
    "domain":   None,  # resolved dynamically from post domain
    "ocean":    {"primary": "#0284C7", "secondary": "#0F172A", "soft": "#E0F2FE"},
    "emerald":  {"primary": "#059669", "secondary": "#064E3B", "soft": "#D1FAE5"},
    "violet":   {"primary": "#7C3AED", "secondary": "#1E1B4B", "soft": "#EDE9FE"},
    "amber":    {"primary": "#D97706", "secondary": "#1C1917", "soft": "#FEF3C7"},
    "crimson":  {"primary": "#E11D48", "secondary": "#1F2937", "soft": "#FFE4E6"},
}

DEFAULT_ACCENT = {"primary": "#2563EB", "secondary": "#0F2540", "soft": "#EEF4FF"}

INK = "#162A45"
SUBINK = "#4B6584"
MUTED = "#7C8FA6"
RED, RED_BG, RED_DARK = "#DC2626", "#FEF2F2", "#991B1B"
GREEN, GREEN_BG, GREEN_DARK = "#059669", "#ECFDF5", "#065F46"
BLUE, BLUE_BG = "#1D4ED8", "#EFF6FF"
PURPLE, PURPLE_BG = "#6D28D9", "#F5F3FF"
NAVY = "#0F172A"
BRAND_LINE = "Ankit Patel  ·  Senior Data Engineering  ·  Healthcare & Biotech"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _wrap(s: str, width: int, max_lines: int | None = None) -> str:
    text = " ".join(str(s or "").split())
    if not text:
        return ""
    lines = textwrap.wrap(text, width=width)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        if len(lines[-1]) > 3:
            lines[-1] = lines[-1][: max(1, width - 1)].rstrip() + "…"
    return "\n".join(lines)


def _domain_key(domain: str) -> str:
    d = (domain or "").lower()
    if "databricks" in d:
        return "databricks"
    if "aws" in d:
        return "aws"
    if "pyspark" in d or "spark" in d:
        return "pyspark"
    if "sql" in d or "dbt" in d or "analytics" in d:
        return "sql"
    return ""


def _resolve_accent(post_data: dict) -> dict:
    theme_name = (post_data.get("visual_theme") or "domain").lower()
    if theme_name in THEME_VARIANTS and THEME_VARIANTS[theme_name] is not None:
        return THEME_VARIANTS[theme_name]
    dk = _domain_key(post_data.get("domain", ""))
    return DOMAIN_ACCENTS.get(dk, DEFAULT_ACCENT)


def _prepare_info(post_data: dict) -> dict:
    """Guarantee a complete, safe-to-render infographic payload."""
    domain = post_data.get("domain", "") or "Data Engineering"
    dk = _domain_key(domain)
    topic = post_data.get("topic", "Data Engineering")
    short_topic = topic.split(" - ")[0].split(" – ")[0].strip()

    default_steps = {
        "databricks": [
            {"label": "Raw Data", "icon": "database"},
            {"label": "Bronze", "icon": "gear"},
            {"label": "Silver", "icon": "refresh"},
            {"label": "Gold", "icon": "chart"},
        ],
        "aws": [
            {"label": "Amazon S3", "icon": "database"},
            {"label": "Lambda", "icon": "gear"},
            {"label": "Glue", "icon": "refresh"},
            {"label": "Redshift", "icon": "database"},
            {"label": "Analytics", "icon": "chart"},
        ],
        "pyspark": [
            {"label": "Extract", "icon": "database"},
            {"label": "Transform", "icon": "gear"},
            {"label": "Optimize", "icon": "refresh"},
            {"label": "Load", "icon": "chart"},
        ],
        "sql": [
            {"label": "Source", "icon": "database"},
            {"label": "Model", "icon": "gear"},
            {"label": "Test", "icon": "check"},
            {"label": "Serve", "icon": "chart"},
        ],
    }
    badge_map = {"databricks": "DBX", "aws": "AWS", "pyspark": "PY", "sql": "SQL"}

    defaults = {
        "title": short_topic.upper()[:70],
        "subtitle": f"A practical look for data engineers working with {domain}",
        "badge": badge_map.get(dk, (domain[:3] or "DE").upper()),
        "problem_heading": "THE REAL PROBLEM",
        "problem_points": [
            "Inconsistent or messy inputs",
            "Manual, error-prone steps",
            "Hard to scale reliably",
            "Costly to fix downstream",
        ],
        "solution_heading": "HOW DATA ENGINEERS HANDLE THIS",
        "pipeline_heading": f"A REAL {domain.upper()} WORKFLOW",
        "pipeline_steps": default_steps.get(dk, default_steps["sql"]),
        "why_heading": "WHY THIS MATTERS",
        "why_matters": [
            {"title": "Builds Trust", "desc": "Stakeholders trust the data", "icon": "shield"},
            {"title": "Saves Time", "desc": "Less rework, fewer re-runs", "icon": "clock"},
            {"title": "Cost Efficient", "desc": "Less wasted compute & storage", "icon": "coin"},
            {"title": "Scales Well", "desc": "Holds up as data grows", "icon": "chart"},
        ],
        "mindset_heading": "KEY MINDSET OF A DATA ENGINEER",
        "mindset_before": "Anyone can move data around.",
        "mindset_after": "Great engineers build systems that hold up.",
        "simple_words_heading": "IN SIMPLE WORDS",
        "simple_words_chain": [domain.split("/")[0].strip()[:16], "Reliable Data"],
        "tagline": "Better data. Better insights. Better impact.",
    }

    raw = post_data.get("infographic")
    info = dict(raw) if isinstance(raw, dict) else {}
    for k, v in defaults.items():
        val = info.get(k)
        if not val or (isinstance(val, str) and not val.strip()):
            info[k] = v

    # Ensure lists are non-empty and bounded
    if not isinstance(info.get("problem_points"), list) or not info["problem_points"]:
        info["problem_points"] = defaults["problem_points"]
    if not isinstance(info.get("pipeline_steps"), list) or not info["pipeline_steps"]:
        info["pipeline_steps"] = defaults["pipeline_steps"]
    if not isinstance(info.get("why_matters"), list) or not info["why_matters"]:
        info["why_matters"] = defaults["why_matters"]
    if not isinstance(info.get("simple_words_chain"), list) or len(info["simple_words_chain"]) < 2:
        info["simple_words_chain"] = defaults["simple_words_chain"]

    info["badge"] = str(info["badge"]).upper()[:4]
    return info


def _section_banner(ax, x, y, w, h, text, bg, fg, icon=None, fontsize=11.0):
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.015,rounding_size=0.08",
            facecolor=bg, edgecolor="none", zorder=3,
        )
    )
    if icon:
        draw_icon(ax, x + h * 0.55, y + h / 2, icon, color=fg, r=h * 0.32, lw=2.0)
        ax.text(
            x + h * 0.98, y + h / 2, text,
            ha="left", va="center", fontsize=fontsize,
            fontweight="bold", color=fg, zorder=4,
        )
    else:
        ax.text(
            x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize,
            fontweight="bold", color=fg, zorder=4,
        )


def _pill(ax, x, y, w, h, text, bg, fg, fontsize=8.5, zorder=4):
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.01,rounding_size=0.1",
            facecolor=bg, edgecolor="none", zorder=zorder,
        )
    )
    ax.text(
        x + w / 2, y + h / 2, text,
        ha="center", va="center", fontsize=fontsize,
        fontweight="bold", color=fg, zorder=zorder + 1,
    )


def _new_canvas(w: float, h: float, bg: str):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    return fig, ax


def _save_fig(fig, output_path: str, bg: str):
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    plt.savefig(output_path, dpi=160, facecolor=bg, edgecolor="none")
    plt.close(fig)


# ── Template 1: Classic Vertical Infographic ──────────────────────────────────

def _render_infographic_vertical(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 10.0, 16.4
    bg = "#FFFFFF"
    primary, secondary = accent["primary"], accent["secondary"]
    fig, ax = _new_canvas(W, H, bg)

    # Top accent stripe
    ax.add_patch(mpatches.Rectangle((0, H - 0.16), W, 0.16, facecolor=primary, edgecolor="none", zorder=5))

    y = H - 0.55
    title_wrapped = _wrap(info["title"], 25, max_lines=3)
    ax.text(
        0.55, y, title_wrapped, ha="left", va="top", fontsize=22,
        fontweight="bold", color=INK, linespacing=1.18, zorder=4,
    )
    _pill(ax, W - 1.85, H - 0.96, 1.3, 0.52, info["badge"], secondary, "#FFFFFF", fontsize=11)

    title_lines = max(1, len(title_wrapped.split("\n")))
    y -= 0.46 * title_lines + 0.28
    if info.get("subtitle"):
        sub_wrapped = _wrap(info["subtitle"], 62, max_lines=2)
        ax.text(0.55, y, sub_wrapped, ha="left", va="top", fontsize=11.0,
                color=SUBINK, style="italic", linespacing=1.25, zorder=4)
        y -= 0.30 * len(sub_wrapped.split("\n")) + 0.22
    ax.plot([0.55, W - 0.55], [y, y], color="#E2E8F0", lw=1.4, zorder=2)
    y -= 0.34

    # Problem section (with proper multi-line wrapping!)
    _section_banner(ax, 0.55, y - 0.44, W - 1.1, 0.44, info["problem_heading"],
                    RED_BG, RED, icon="warning")
    y -= 0.72
    for pt in info["problem_points"][:4]:
        wrapped = _wrap(str(pt), 52, max_lines=2)
        n_lines = len(wrapped.split("\n"))
        draw_icon(ax, 0.85, y, "cross", color=RED, r=0.10, lw=2.1)
        ax.text(1.16, y, wrapped, ha="left", va="center", fontsize=10.0,
                color=INK, linespacing=1.2, zorder=4)
        y -= 0.28 + 0.16 * n_lines
    y -= 0.14

    # Solution banner + pipeline flow
    _section_banner(ax, 0.55, y - 0.44, W - 1.1, 0.44, info["solution_heading"],
                    GREEN_BG, GREEN, icon="check")
    y -= 0.74
    ax.text(W / 2, y, info["pipeline_heading"], ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=secondary, zorder=4)
    y -= 0.72

    steps = info["pipeline_steps"][:5]
    n = len(steps)
    margin = 1.15
    span = W - 2 * margin
    step_x = [margin + span * (i / max(n - 1, 1)) for i in range(n)]
    node_r = 0.48
    for i, step in enumerate(steps):
        cx = step_x[i]
        ax.add_patch(mpatches.Circle((cx, y), node_r, facecolor=primary, alpha=0.14, edgecolor="none", zorder=4))
        ax.add_patch(mpatches.Circle((cx, y), node_r * 0.78, facecolor="#FFFFFF", edgecolor=primary, lw=2.0, zorder=5))
        draw_icon(ax, cx, y, step.get("icon", "gear"), color=primary, r=node_r * 0.42, lw=2.0, zorder=6)
        ax.text(cx, y - node_r - 0.20, _wrap(str(step.get("label", "")), 13, max_lines=2),
                ha="center", va="top", fontsize=9.0, fontweight="bold", color=INK, zorder=6)
        if i < n - 1:
            ax.annotate("", xy=(step_x[i + 1] - node_r - 0.06, y), xytext=(cx + node_r + 0.06, y),
                        arrowprops=dict(arrowstyle="-|>", color="#CBD5E1", lw=1.8), zorder=3)
    y -= node_r + 0.72

    # Why this matters (2x2)
    _section_banner(ax, 0.55, y - 0.44, W - 1.1, 0.44, info["why_heading"], BLUE_BG, BLUE)
    y -= 0.62
    why = info["why_matters"][:4]
    card_w = (W - 1.1 - 0.30) / 2
    card_h = 1.32
    for i, item in enumerate(why):
        col, row = i % 2, i // 2
        cx0 = 0.55 + col * (card_w + 0.30)
        cy0 = y - row * (card_h + 0.18) - card_h
        ax.add_patch(
            mpatches.FancyBboxPatch(
                (cx0, cy0), card_w, card_h,
                boxstyle="round,pad=0.02,rounding_size=0.09",
                facecolor="#F8FAFC", edgecolor="#E2E8F0", lw=1.0, zorder=3,
            )
        )
        draw_icon(ax, cx0 + 0.42, cy0 + card_h - 0.40, item.get("icon", "star"),
                  color=primary, r=0.22, lw=2.1)
        ax.text(cx0 + 0.80, cy0 + card_h - 0.40, _wrap(str(item.get("title", "")), 18, max_lines=1),
                ha="left", va="center", fontsize=10.2, fontweight="bold", color=INK, zorder=4)
        ax.text(cx0 + 0.25, cy0 + card_h - 0.78, _wrap(str(item.get("desc", "")), 28, max_lines=2),
                ha="left", va="top", fontsize=8.8, color=SUBINK, linespacing=1.25, zorder=4)
    rows_used = (len(why) + 1) // 2
    y -= rows_used * (card_h + 0.18) + 0.18

    # Mindset before/after
    _section_banner(ax, 0.55, y - 0.44, W - 1.1, 0.44, info["mindset_heading"], PURPLE_BG, PURPLE)
    y -= 0.62
    half_w = (W - 1.1 - 0.56) / 2
    box_h = 0.82
    ax.add_patch(mpatches.FancyBboxPatch((0.55, y - box_h), half_w, box_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.1",
                                         facecolor=RED_BG, edgecolor="none", zorder=3))
    ax.text(0.55 + half_w / 2, y - box_h / 2, _wrap(info["mindset_before"], 26, max_lines=2),
            ha="center", va="center", fontsize=9.2, color=RED_DARK, fontweight="bold", zorder=4)
    ax.annotate("", xy=(0.55 + half_w + 0.48, y - box_h / 2), xytext=(0.55 + half_w + 0.08, y - box_h / 2),
                arrowprops=dict(arrowstyle="-|>", color=PURPLE, lw=2.2), zorder=4)
    ax.add_patch(mpatches.FancyBboxPatch((0.55 + half_w + 0.56, y - box_h), half_w, box_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.1",
                                         facecolor=GREEN_BG, edgecolor="none", zorder=3))
    ax.text(0.55 + half_w + 0.56 + half_w / 2, y - box_h / 2, _wrap(info["mindset_after"], 26, max_lines=2),
            ha="center", va="center", fontsize=9.2, color=GREEN_DARK, fontweight="bold", zorder=4)
    y -= box_h + 0.28

    # Footer navy box (flows cleanly below mindset with no overlap)
    footer_h = 1.62
    box_top = y
    ax.add_patch(mpatches.FancyBboxPatch((0.55, box_top - footer_h), W - 1.1, footer_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.12",
                                         facecolor=NAVY, edgecolor="none", zorder=3))
    _pill(ax, 0.80, box_top - 0.48, 2.4, 0.34, info["simple_words_heading"], primary, "#FFFFFF", fontsize=8.3)
    chain = info["simple_words_chain"][:2]
    ax.text(0.82, box_top - 0.90, f"{chain[0]}   →   {chain[1]}",
            ha="left", va="center", fontsize=14.0, fontweight="bold", color="#FFFFFF", zorder=5)
    ax.text(0.82, box_top - footer_h + 0.28, _wrap(info["tagline"], 58, max_lines=1),
            ha="left", va="bottom", fontsize=9.2, color="#CBD5E1", zorder=5)

    # Brand + hashtags
    ax.text(W / 2, 0.62, BRAND_LINE, ha="center", va="center", fontsize=8.0,
            color=MUTED, fontweight="bold", zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(W / 2, 0.32, _wrap(hashtags, 78, max_lines=1), ha="center", va="center",
                fontsize=7.6, color="#94A3B8", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Template 2: Dark Landscape Architecture Blueprint ─────────────────────────

def _render_pipeline_blueprint(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 12.0, 7.2
    bg = "#0B1320"
    panel_bg = "#131F33"
    border = "#24344D"
    primary = accent["primary"]
    fig, ax = _new_canvas(W, H, bg)

    # Subtle blueprint dot matrix
    xs = [0.4 * i for i in range(1, int(W / 0.4))]
    ys = [0.4 * j for j in range(1, int(H / 0.4))]
    gx, gy = [], []
    for xx in xs:
        for yy in ys:
            gx.append(xx)
            gy.append(yy)
    ax.scatter(gx, gy, s=3, color="#1E2F4A", alpha=0.65, zorder=1)

    # Header
    domain_label = (post_data.get("domain") or "DATA ENGINEERING").upper()
    _pill(ax, 0.55, H - 0.80, 3.3, 0.36, f"ARCHITECTURE BLUEPRINT · {domain_label[:16]}",
          panel_bg, primary, fontsize=7.6)
    _pill(ax, W - 1.55, H - 0.85, 1.0, 0.44, info["badge"], primary, "#FFFFFF", fontsize=10.5)

    ax.text(0.55, H - 1.02, _wrap(info["title"], 44, max_lines=2), ha="left", va="top",
            fontsize=20.0, fontweight="bold", color="#F8FAFC", linespacing=1.15, zorder=4)
    ax.text(0.55, H - 1.78, _wrap(info["subtitle"], 85, max_lines=1), ha="left", va="top",
            fontsize=10.0, color="#94A3B8", zorder=4)

    # Thin glowing rule
    ax.plot([0.55, W - 0.55], [H - 2.15, H - 2.15], color=border, lw=1.2, zorder=2)
    ax.plot([0.55, 2.8], [H - 2.15, H - 2.15], color=primary, lw=2.8, zorder=3)

    # Main horizontal architecture pipeline
    ax.text(0.55, H - 2.48, info["pipeline_heading"], ha="left", va="center",
            fontsize=9.2, fontweight="bold", color="#CBD5E1", zorder=4)

    steps = info["pipeline_steps"][:5]
    n = len(steps)
    gap = 0.42
    card_w = (W - 1.1 - gap * (n - 1)) / n
    card_h = 1.85
    cy0 = H - 4.62
    for i, step in enumerate(steps):
        cx0 = 0.55 + i * (card_w + gap)
        ax.add_patch(
            mpatches.FancyBboxPatch(
                (cx0, cy0), card_w, card_h,
                boxstyle="round,pad=0.02,rounding_size=0.10",
                facecolor=panel_bg, edgecolor=border, lw=1.3, zorder=3,
            )
        )
        ax.add_patch(mpatches.Rectangle((cx0, cy0 + card_h - 0.08), card_w, 0.08,
                                        facecolor=primary, edgecolor="none", zorder=4))
        ax.text(cx0 + 0.16, cy0 + card_h - 0.28, f"0{i + 1}", ha="left", va="center",
                fontsize=8.2, fontweight="bold", color=primary, zorder=5)
        ax.add_patch(mpatches.Circle((cx0 + card_w / 2, cy0 + 1.05), 0.34,
                                     facecolor="#0B1320", edgecolor=primary, lw=1.8, zorder=4))
        draw_icon(ax, cx0 + card_w / 2, cy0 + 1.05, step.get("icon", "gear"),
                  color="#F8FAFC", r=0.18, lw=1.9, zorder=5)
        ax.text(cx0 + card_w / 2, cy0 + 0.38, _wrap(str(step.get("label", "")), 14, max_lines=2),
                ha="center", va="center", fontsize=9.8, fontweight="bold", color="#F1F5F9", zorder=5)
        if i < n - 1:
            ax.annotate("", xy=(cx0 + card_w + gap - 0.03, cy0 + card_h / 2),
                        xytext=(cx0 + card_w + 0.03, cy0 + card_h / 2),
                        arrowprops=dict(arrowstyle="-|>", color=primary, lw=2.2), zorder=5)

    # Bottom two-panel strip: Pitfalls (left) + Takeaway (right)
    bot_y = 0.78
    bot_h = 1.48
    left_w = 6.7
    right_w = W - 1.1 - left_w - 0.35

    ax.add_patch(mpatches.FancyBboxPatch((0.55, bot_y), left_w, bot_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor="#171C28", edgecolor="#3B2430", lw=1.1, zorder=3))
    ax.text(0.80, bot_y + bot_h - 0.28, "WATCH OUT FOR", ha="left", va="center",
            fontsize=8.2, fontweight="bold", color="#F87171", zorder=4)
    for idx, pt in enumerate(info["problem_points"][:4]):
        col, row = idx % 2, idx // 2
        px = 0.80 + col * 3.25
        py = bot_y + bot_h - 0.66 - row * 0.50
        draw_icon(ax, px, py, "warning", color="#F87171", r=0.09, lw=1.6, zorder=4)
        ax.text(px + 0.20, py, _wrap(str(pt), 30, max_lines=2), ha="left", va="center",
                fontsize=7.9, color="#E2E8F0", linespacing=1.18, zorder=4)

    rx0 = 0.55 + left_w + 0.35
    ax.add_patch(mpatches.FancyBboxPatch((rx0, bot_y), right_w, bot_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor=panel_bg, edgecolor=primary, lw=1.3, zorder=3))
    ax.text(rx0 + 0.25, bot_y + bot_h - 0.28, info["simple_words_heading"],
            ha="left", va="center", fontsize=8.0, fontweight="bold", color=primary, zorder=4)
    chain = info["simple_words_chain"][:2]
    ax.text(rx0 + 0.25, bot_y + 0.72, f"{chain[0]}  →  {chain[1]}",
            ha="left", va="center", fontsize=12.0, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(rx0 + 0.25, bot_y + 0.28, _wrap(info["tagline"], 38, max_lines=1),
            ha="left", va="center", fontsize=8.2, color="#94A3B8", zorder=4)

    # Footer
    ax.text(0.55, 0.36, BRAND_LINE, ha="left", va="center", fontsize=7.8,
            color="#64748B", fontweight="bold", zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(W - 0.55, 0.36, _wrap(hashtags, 60, max_lines=1), ha="right", va="center",
                fontsize=7.6, color="#64748B", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Template 3: Bold Split Myth vs Reality ────────────────────────────────────

def _render_myth_vs_reality(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 11.5, 8.2
    bg = "#F8FAFC"
    primary, secondary = accent["primary"], accent["secondary"]
    fig, ax = _new_canvas(W, H, bg)

    # Header bar
    ax.add_patch(mpatches.Rectangle((0, H - 0.14), W, 0.14, facecolor=primary, edgecolor="none", zorder=5))
    ax.text(0.55, H - 0.48, _wrap(info["title"], 44, max_lines=2), ha="left", va="top",
            fontsize=19.5, fontweight="bold", color=INK, linespacing=1.15, zorder=4)
    _pill(ax, W - 1.65, H - 0.88, 1.1, 0.46, info["badge"], secondary, "#FFFFFF", fontsize=10.5)
    ax.text(0.55, H - 1.32, _wrap(info["subtitle"], 84, max_lines=1), ha="left", va="top",
            fontsize=10.0, color=SUBINK, style="italic", zorder=4)

    # Split columns
    col_gap = 0.46
    col_w = (W - 1.1 - col_gap) / 2
    col_y = 1.68
    col_h = H - 3.30
    lx0 = 0.55
    rx0 = lx0 + col_w + col_gap

    # LEFT: Myth / Common Approach
    ax.add_patch(mpatches.FancyBboxPatch((lx0, col_y), col_w, col_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.12",
                                         facecolor="#FFF1F2", edgecolor="#FECDD3", lw=1.3, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((lx0, col_y + col_h - 0.64), col_w, 0.64,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor="#BE123C", edgecolor="none", zorder=3))
    draw_icon(ax, lx0 + 0.38, col_y + col_h - 0.32, "cross", color="#FFFFFF", r=0.14, lw=2.3, zorder=4)
    ax.text(lx0 + 0.66, col_y + col_h - 0.32, "COMMON MYTH  /  BEFORE",
            ha="left", va="center", fontsize=10.2, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(lx0 + 0.30, col_y + col_h - 1.00, f"“{_wrap(info['mindset_before'], 36, max_lines=2)}”",
            ha="left", va="top", fontsize=11.0, fontweight="bold", color=RED_DARK,
            style="italic", linespacing=1.22, zorder=4)
    ax.plot([lx0 + 0.30, lx0 + col_w - 0.30], [col_y + col_h - 1.72, col_y + col_h - 1.72],
            color="#FECDD3", lw=1.2, zorder=3)
    py = col_y + col_h - 2.08
    for pt in info["problem_points"][:4]:
        draw_icon(ax, lx0 + 0.42, py, "cross", color="#E11D48", r=0.10, lw=2.0, zorder=4)
        ax.text(lx0 + 0.70, py, _wrap(str(pt), 36, max_lines=2), ha="left", va="center",
                fontsize=9.6, color="#4C0519", linespacing=1.18, zorder=4)
        py -= 0.72

    # RIGHT: Reality / Best Practice
    ax.add_patch(mpatches.FancyBboxPatch((rx0, col_y), col_w, col_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.12",
                                         facecolor="#ECFDF5", edgecolor="#A7F3D0", lw=1.3, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((rx0, col_y + col_h - 0.64), col_w, 0.64,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor="#047857", edgecolor="none", zorder=3))
    draw_icon(ax, rx0 + 0.38, col_y + col_h - 0.32, "check", color="#FFFFFF", r=0.14, lw=2.3, zorder=4)
    ax.text(rx0 + 0.66, col_y + col_h - 0.32, "REALITY  /  WHAT WORKS",
            ha="left", va="center", fontsize=10.2, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(rx0 + 0.30, col_y + col_h - 1.00, f"“{_wrap(info['mindset_after'], 36, max_lines=2)}”",
            ha="left", va="top", fontsize=11.0, fontweight="bold", color=GREEN_DARK,
            style="italic", linespacing=1.22, zorder=4)
    ax.plot([rx0 + 0.30, rx0 + col_w - 0.30], [col_y + col_h - 1.72, col_y + col_h - 1.72],
            color="#A7F3D0", lw=1.2, zorder=3)
    py = col_y + col_h - 2.08
    for item in info["why_matters"][:4]:
        draw_icon(ax, rx0 + 0.42, py, item.get("icon", "check"), color="#059669", r=0.13, lw=1.9, zorder=4)
        txt = f"{item.get('title', '')} — {item.get('desc', '')}".strip(" —")
        ax.text(rx0 + 0.72, py, _wrap(txt, 38, max_lines=2), ha="left", va="center",
                fontsize=9.4, color="#064E3B", fontweight="bold", linespacing=1.18, zorder=4)
        py -= 0.72

    # Center VS badge
    ax.add_patch(mpatches.Circle((W / 2, col_y + col_h / 2 + 0.12), 0.38,
                                 facecolor=NAVY, edgecolor="#FFFFFF", lw=3.0, zorder=6))
    ax.text(W / 2, col_y + col_h / 2 + 0.12, "VS", ha="center", va="center",
            fontsize=11.5, fontweight="bold", color="#FFFFFF", zorder=7)

    # Bottom takeaway strip
    ax.add_patch(mpatches.FancyBboxPatch((0.55, 0.72), W - 1.1, 0.72,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor=NAVY, edgecolor="none", zorder=3))
    chain = info["simple_words_chain"][:2]
    ax.text(0.85, 1.08, f"{chain[0]}  →  {chain[1]}", ha="left", va="center",
            fontsize=11.5, fontweight="bold", color=primary, zorder=4)
    ax.text(W - 0.85, 1.08, _wrap(info["tagline"], 52, max_lines=1), ha="right", va="center",
            fontsize=9.2, color="#E2E8F0", zorder=4)

    # Footer
    ax.text(0.55, 0.34, BRAND_LINE, ha="left", va="center", fontsize=7.8,
            color=MUTED, fontweight="bold", zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(W - 0.55, 0.34, _wrap(hashtags, 60, max_lines=1), ha="right", va="center",
                fontsize=7.6, color="#94A3B8", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Template 4: Editorial Numbered Playbook ───────────────────────────────────

def _render_numbered_playbook(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 10.0, 13.0
    bg = "#FAF7F2"
    primary, secondary = accent["primary"], accent["secondary"]
    fig, ax = _new_canvas(W, H, bg)

    # Bold editorial left spine
    ax.add_patch(mpatches.Rectangle((0, 0), 0.22, H, facecolor=primary, edgecolor="none", zorder=5))

    y = H - 0.62
    _pill(ax, 0.65, y - 0.22, 2.85, 0.34, "DATA ENGINEERING PLAYBOOK", secondary, "#FFFFFF", fontsize=7.8)
    _pill(ax, W - 1.65, y - 0.28, 1.08, 0.44, info["badge"], primary, "#FFFFFF", fontsize=10.5)

    y -= 0.62
    title_wrapped = _wrap(info["title"], 24, max_lines=3)
    ax.text(0.65, y, title_wrapped, ha="left", va="top", fontsize=23,
            fontweight="bold", color=INK, linespacing=1.14, zorder=4)
    y -= 0.48 * len(title_wrapped.split("\n")) + 0.22
    ax.text(0.65, y, _wrap(info["subtitle"], 58, max_lines=2), ha="left", va="top",
            fontsize=10.6, color=SUBINK, linespacing=1.25, zorder=4)
    y -= 0.72

    # Compact horizontal flow ribbon
    steps = info["pipeline_steps"][:5]
    n = len(steps)
    rib_w = W - 1.25
    chip_gap = 0.26
    chip_w = (rib_w - chip_gap * (n - 1)) / n
    for i, st in enumerate(steps):
        cx0 = 0.65 + i * (chip_w + chip_gap)
        ax.add_patch(mpatches.FancyBboxPatch((cx0, y - 0.46), chip_w, 0.46,
                                             boxstyle="round,pad=0.01,rounding_size=0.08",
                                             facecolor="#FFFFFF", edgecolor="#E5DED3", lw=1.1, zorder=3))
        ax.text(cx0 + chip_w / 2, y - 0.23, _wrap(str(st.get("label", "")), 14, max_lines=2),
                ha="center", va="center", fontsize=7.8, fontweight="bold", color=INK, zorder=4)
        if i < n - 1:
            ax.annotate("", xy=(cx0 + chip_w + chip_gap - 0.02, y - 0.23),
                        xytext=(cx0 + chip_w + 0.02, y - 0.23),
                        arrowprops=dict(arrowstyle="-|>", color=primary, lw=1.6), zorder=4)
    y -= 0.82

    # Oversized numbered cards (01..04)
    why = info["why_matters"][:4]
    row_h = 1.32
    for i, item in enumerate(why):
        card_bg = "#FFFFFF" if i % 2 == 0 else "#F2ECE1"
        ry0 = y - row_h
        ax.add_patch(mpatches.FancyBboxPatch((0.65, ry0), W - 1.25, row_h,
                                             boxstyle="round,pad=0.02,rounding_size=0.10",
                                             facecolor=card_bg, edgecolor="#E5DED3", lw=1.0, zorder=2))
        ax.text(1.18, ry0 + row_h / 2, f"0{i + 1}", ha="center", va="center",
                fontsize=24, fontweight="bold", color=primary, zorder=4)
        ax.plot([1.72, 1.72], [ry0 + 0.26, ry0 + row_h - 0.26], color="#DFD6C7", lw=1.4, zorder=3)
        ax.text(2.00, ry0 + row_h - 0.36, _wrap(str(item.get("title", "")), 26, max_lines=1),
                ha="left", va="center", fontsize=12.0, fontweight="bold", color=INK, zorder=4)
        ax.text(2.00, ry0 + 0.44, _wrap(str(item.get("desc", "")), 44, max_lines=2),
                ha="left", va="center", fontsize=9.6, color=SUBINK, linespacing=1.22, zorder=4)
        draw_icon(ax, W - 1.18, ry0 + row_h / 2, item.get("icon", "star"),
                  color=secondary, r=0.25, lw=2.0, zorder=4)
        y = ry0 - 0.18

    # Pro tip / mindset callout (strictly below card 04)
    call_h = 1.40
    call_y = y - call_h - 0.08
    ax.add_patch(mpatches.FancyBboxPatch((0.65, call_y), W - 1.25, call_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.10",
                                         facecolor=secondary, edgecolor="none", zorder=3))
    ax.text(0.95, call_y + call_h - 0.28, "ENGINEER MINDSET", ha="left", va="center",
            fontsize=8.0, fontweight="bold", color=primary, zorder=4)
    ax.text(0.95, call_y + 0.66, _wrap(f"Skip: {info['mindset_before']}   →   Do: {info['mindset_after']}",
                                        58, max_lines=2),
            ha="left", va="center", fontsize=10.2, fontweight="bold", color="#FFFFFF",
            linespacing=1.25, zorder=4)
    ax.text(0.95, call_y + 0.22, _wrap(info["tagline"], 62, max_lines=1),
            ha="left", va="center", fontsize=8.8, color="#CBD5E1", style="italic", zorder=4)

    ax.text(0.65, 0.62, BRAND_LINE, ha="left", va="center", fontsize=7.9,
            color=MUTED, fontweight="bold", zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(0.65, 0.32, _wrap(hashtags, 74, max_lines=1), ha="left", va="center",
                fontsize=7.6, color="#94A3B8", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Template 5: Modern Bento Grid Dashboard ───────────────────────────────────

def _render_bento_grid(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 11.0, 11.0
    bg = "#EDF1F5"
    primary, secondary = accent["primary"], accent["secondary"]
    fig, ax = _new_canvas(W, H, bg)

    pad = 0.50
    gap = 0.26
    inner_w = W - 2 * pad

    # Row 1: Hero tile
    r1_h = 2.25
    r1_y = H - pad - r1_h
    ax.add_patch(mpatches.FancyBboxPatch((pad, r1_y), inner_w, r1_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.18",
                                         facecolor="#FFFFFF", edgecolor="#DCE3EC", lw=1.2, zorder=2))
    domain_label = (post_data.get("domain") or "DATA ENGINEERING").upper()
    _pill(ax, pad + 0.36, r1_y + r1_h - 0.56, 2.7, 0.34, domain_label[:20],
          accent["soft"], primary, fontsize=7.9)
    _pill(ax, W - pad - 1.38, r1_y + r1_h - 0.62, 1.02, 0.44, info["badge"],
          secondary, "#FFFFFF", fontsize=10.5)
    ax.text(pad + 0.36, r1_y + r1_h - 0.78, _wrap(info["title"], 34, max_lines=2),
            ha="left", va="top", fontsize=20.0, fontweight="bold", color=INK, linespacing=1.14, zorder=4)
    ax.text(pad + 0.36, r1_y + 0.28, _wrap(info["subtitle"], 68, max_lines=1),
            ha="left", va="bottom", fontsize=10.2, color=SUBINK, zorder=4)

    # Row 2: Asymmetric split (Left dark problem tile 58%, Right accent simple-words tile 42%)
    r2_h = 2.55
    r2_y = r1_y - gap - r2_h
    lw = inner_w * 0.57
    rw = inner_w - lw - gap

    ax.add_patch(mpatches.FancyBboxPatch((pad, r2_y), lw, r2_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.18",
                                         facecolor=secondary, edgecolor="none", zorder=2))
    ax.text(pad + 0.34, r2_y + r2_h - 0.36, info["problem_heading"], ha="left", va="center",
            fontsize=8.6, fontweight="bold", color=primary, zorder=4)
    py = r2_y + r2_h - 0.74
    for pt in info["problem_points"][:4]:
        draw_icon(ax, pad + 0.40, py, "cross", color="#F87171", r=0.09, lw=1.9, zorder=4)
        ax.text(pad + 0.66, py, _wrap(str(pt), 42, max_lines=2), ha="left", va="center",
                fontsize=9.0, color="#F1F5F9", linespacing=1.18, zorder=4)
        py -= 0.48

    rx0 = pad + lw + gap
    ax.add_patch(mpatches.FancyBboxPatch((rx0, r2_y), rw, r2_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.18",
                                         facecolor=primary, edgecolor="none", zorder=2))
    ax.text(rx0 + 0.34, r2_y + r2_h - 0.36, info["simple_words_heading"], ha="left", va="center",
            fontsize=8.4, fontweight="bold", color="#FFFFFF", alpha=0.88, zorder=4)
    chain = info["simple_words_chain"][:2]
    ax.text(rx0 + 0.34, r2_y + 1.48, _wrap(chain[0], 16, max_lines=1), ha="left", va="center",
            fontsize=15.5, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(rx0 + 0.34, r2_y + 1.10, "↓", ha="left", va="center",
            fontsize=16.0, fontweight="bold", color="#FFFFFF", alpha=0.85, zorder=4)
    ax.text(rx0 + 0.34, r2_y + 0.72, _wrap(chain[1], 16, max_lines=1), ha="left", va="center",
            fontsize=15.5, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(rx0 + 0.34, r2_y + 0.24, _wrap(info["tagline"], 38, max_lines=2), ha="left", va="bottom",
            fontsize=8.3, color="#FFFFFF", alpha=0.92, zorder=4)

    # Row 3: 2x2 Bento Why-This-Matters tiles
    r3_h = 3.05
    r3_y = r2_y - gap - r3_h
    tw = (inner_w - gap) / 2
    th = (r3_h - gap) / 2
    tile_bgs = ["#FFFFFF", accent["soft"], accent["soft"], "#FFFFFF"]
    for i, item in enumerate(info["why_matters"][:4]):
        col, row = i % 2, i // 2
        tx0 = pad + col * (tw + gap)
        ty0 = r3_y + (1 - row) * (th + gap)
        ax.add_patch(mpatches.FancyBboxPatch((tx0, ty0), tw, th,
                                             boxstyle="round,pad=0.02,rounding_size=0.16",
                                             facecolor=tile_bgs[i], edgecolor="#DCE3EC", lw=1.0, zorder=2))
        ax.add_patch(mpatches.Circle((tx0 + 0.46, ty0 + th - 0.44), 0.26,
                                     facecolor="#FFFFFF" if i in (1, 2) else accent["soft"],
                                     edgecolor="none", zorder=3))
        draw_icon(ax, tx0 + 0.46, ty0 + th - 0.44, item.get("icon", "star"),
                  color=primary, r=0.16, lw=1.9, zorder=4)
        ax.text(tx0 + 0.88, ty0 + th - 0.44, _wrap(str(item.get("title", "")), 18, max_lines=1),
                ha="left", va="center", fontsize=11.0, fontweight="bold", color=INK, zorder=4)
        ax.text(tx0 + 0.28, ty0 + th - 0.88, _wrap(str(item.get("desc", "")), 34, max_lines=2),
                ha="left", va="top", fontsize=9.1, color=SUBINK, linespacing=1.22, zorder=4)

    # Row 4: Slim pipeline strip
    r4_h = 1.02
    r4_y = r3_y - gap - r4_h
    ax.add_patch(mpatches.FancyBboxPatch((pad, r4_y), inner_w, r4_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.16",
                                         facecolor="#FFFFFF", edgecolor="#DCE3EC", lw=1.0, zorder=2))
    steps = info["pipeline_steps"][:5]
    n = len(steps)
    sgap = 0.28
    sw = (inner_w - 0.60 - sgap * (n - 1)) / n
    for i, st in enumerate(steps):
        sx0 = pad + 0.30 + i * (sw + sgap)
        ax.add_patch(mpatches.FancyBboxPatch((sx0, r4_y + 0.22), sw, 0.58,
                                             boxstyle="round,pad=0.01,rounding_size=0.10",
                                             facecolor=accent["soft"], edgecolor="none", zorder=3))
        ax.text(sx0 + sw / 2, r4_y + 0.51, _wrap(str(st.get("label", "")), 14, max_lines=2),
                ha="center", va="center", fontsize=8.0, fontweight="bold", color=secondary, zorder=4)
        if i < n - 1:
            ax.annotate("", xy=(sx0 + sw + sgap - 0.02, r4_y + 0.51),
                        xytext=(sx0 + sw + 0.02, r4_y + 0.51),
                        arrowprops=dict(arrowstyle="-|>", color=primary, lw=1.8), zorder=4)

    # Footer
    ax.text(pad, 0.38, BRAND_LINE, ha="left", va="center", fontsize=7.9,
            color=MUTED, fontweight="bold", zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(W - pad, 0.38, _wrap(hashtags, 54, max_lines=1), ha="right", va="center",
                fontsize=7.6, color="#94A3B8", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Template 6: Minimalist Dark Spotlight Card ────────────────────────────────

def _render_spotlight_card(post_data: dict, info: dict, accent: dict, output_path: str):
    W, H = 10.8, 10.8
    bg = accent["secondary"]
    primary = accent["primary"]
    fig, ax = _new_canvas(W, H, bg)

    # Decorative ambient geometric rings
    ax.add_patch(mpatches.Circle((W + 0.6, H + 0.2), 4.0, facecolor=primary, alpha=0.12, edgecolor="none", zorder=1))
    ax.add_patch(mpatches.Circle((-0.8, -0.4), 3.4, facecolor="#FFFFFF", alpha=0.04, edgecolor="none", zorder=1))
    ax.add_patch(mpatches.Rectangle((0, 0), W, 0.16, facecolor=primary, edgecolor="none", zorder=5))

    # Top bar
    domain_label = (post_data.get("domain") or "DATA ENGINEERING").upper()
    _pill(ax, 0.72, H - 1.02, 2.75, 0.40, domain_label[:20], primary, "#FFFFFF", fontsize=8.4)
    ax.text(W - 0.72, H - 0.82, "ANKIT PATEL  ·  DATA ENGINEERING",
            ha="right", va="center", fontsize=8.4, fontweight="bold", color="#94A3B8", zorder=4)

    # Hero headline
    title_wrapped = _wrap(info["title"], 22, max_lines=3)
    ax.text(0.72, H - 1.85, title_wrapped, ha="left", va="top", fontsize=27.0,
            fontweight="bold", color="#FFFFFF", linespacing=1.15, zorder=4)
    t_lines = len(title_wrapped.split("\n"))
    rule_y = H - 1.98 - 0.58 * t_lines
    ax.add_patch(mpatches.Rectangle((0.72, rule_y), 1.65, 0.10, facecolor=primary, edgecolor="none", zorder=4))
    ax.text(0.72, rule_y - 0.28, _wrap(info["subtitle"], 56, max_lines=2), ha="left", va="top",
            fontsize=11.8, color="#CBD5E1", linespacing=1.3, zorder=4)

    # 4 compact takeaway pillars
    why = info["why_matters"][:4]
    gy = 3.22
    gh = 1.85
    gap = 0.22
    cw = (W - 1.44 - gap * 3) / 4
    for i, item in enumerate(why):
        cx0 = 0.72 + i * (cw + gap)
        ax.add_patch(mpatches.FancyBboxPatch((cx0, gy), cw, gh,
                                             boxstyle="round,pad=0.02,rounding_size=0.14",
                                             facecolor="#FFFFFF", alpha=0.07, edgecolor="#FFFFFF",
                                             lw=0.8, zorder=2))
        draw_icon(ax, cx0 + cw / 2, gy + gh - 0.48, item.get("icon", "star"),
                  color=primary, r=0.22, lw=2.1, zorder=4)
        ax.text(cx0 + cw / 2, gy + 0.88, _wrap(str(item.get("title", "")), 13, max_lines=2),
                ha="center", va="center", fontsize=9.6, fontweight="bold", color="#FFFFFF", zorder=4)
        ax.text(cx0 + cw / 2, gy + 0.40, _wrap(str(item.get("desc", "")), 20, max_lines=3),
                ha="center", va="center", fontsize=7.6, color="#CBD5E1", linespacing=1.18, zorder=4)

    # Mindset shift bar
    bar_y = 1.68
    bar_h = 1.06
    ax.add_patch(mpatches.FancyBboxPatch((0.72, bar_y), W - 1.44, bar_h,
                                         boxstyle="round,pad=0.02,rounding_size=0.14",
                                         facecolor="#000000", alpha=0.28, edgecolor=primary, lw=1.2, zorder=3))
    ax.text(1.06, bar_y + bar_h / 2, _wrap(f"Before: {info['mindset_before']}", 34, max_lines=2),
            ha="left", va="center", fontsize=8.9, color="#FCA5A5", fontweight="bold", zorder=4)
    ax.text(W / 2, bar_y + bar_h / 2, "→", ha="center", va="center",
            fontsize=18.0, fontweight="bold", color=primary, zorder=4)
    ax.text(W - 1.06, bar_y + bar_h / 2, _wrap(f"After: {info['mindset_after']}", 34, max_lines=2),
            ha="right", va="center", fontsize=8.9, color="#6EE7B7", fontweight="bold", zorder=4)

    # Closing tagline + hashtags
    ax.text(0.72, 1.02, _wrap(info["tagline"], 58, max_lines=1),
            ha="left", va="center", fontsize=10.6, fontweight="bold", color="#F1F5F9", zorder=4)
    chain = info["simple_words_chain"][:2]
    ax.text(W - 0.72, 1.02, f"{chain[0]}  →  {chain[1]}",
            ha="right", va="center", fontsize=10.2, fontweight="bold", color=primary, zorder=4)
    hashtags = post_data.get("hashtags") or ""
    if hashtags:
        ax.text(0.72, 0.56, _wrap(hashtags, 74, max_lines=1),
                ha="left", va="center", fontsize=8.0, color="#94A3B8", zorder=4)

    _save_fig(fig, output_path, bg)


# ── Slide 2: Companion Deep-Dive Explanation Slide ────────────────────────────

# Match Slide 1's visual tone (dark vs light/warm) and aspect ratio so LinkedIn
# renders the pair as a cohesive 2-slide carousel.
_DARK_TEMPLATES = {"pipeline_blueprint", "spotlight_card"}
_SLIDE2_SIZES = {
    "infographic_vertical": (10.0, 14.0),
    "pipeline_blueprint":   (12.0, 9.8),
    "myth_vs_reality":      (11.5, 9.6),
    "numbered_playbook":    (10.0, 12.6),
    "bento_grid":           (11.0, 11.0),
    "spotlight_card":       (10.8, 10.8),
}


def should_render_explanation_slide(post_data: dict) -> bool:
    """Return True only when post_data explicitly requests a valid Slide 2."""
    exp = post_data.get("explanation_slide")
    if not isinstance(exp, dict) or exp.get("needed") is not True:
        return False
    items = exp.get("items")
    if not isinstance(items, list):
        return False
    valid = [
        it for it in items
        if isinstance(it, dict) and (str(it.get("label", "")).strip() and str(it.get("detail", "")).strip())
    ]
    return len(valid) >= 2


def render_explanation_slide(post_data: dict, output_path: str = "post_image_2.png") -> bool:
    """Render Slide 2 explaining the concepts/steps shown on Slide 1."""
    try:
        exp = post_data.get("explanation_slide") or {}
        info = _prepare_info(post_data)
        accent = _resolve_accent(post_data)
        template = (post_data.get("visual_template") or "infographic_vertical").strip()
        is_dark = template in _DARK_TEMPLATES
        W, H = _SLIDE2_SIZES.get(template, (10.8, 10.8))

        primary = accent["primary"]
        secondary = accent["secondary"]
        if is_dark:
            bg = "#0B1320" if template == "pipeline_blueprint" else secondary
            card_bg = "#131F33" if template == "pipeline_blueprint" else "#FFFFFF"
            card_alpha = 1.0 if template == "pipeline_blueprint" else 0.07
            card_border = "#24344D" if template == "pipeline_blueprint" else "#FFFFFF"
            title_col = "#F8FAFC"
            sub_col = "#94A3B8"
            body_col = "#E2E8F0"
            ex_bg = "#0B1320" if template == "pipeline_blueprint" else "#000000"
            ex_col = "#CBD5E1"
            footer_col = "#94A3B8"
            take_bg = primary
            take_fg = "#FFFFFF"
        else:
            bg = "#FAF7F2" if template == "numbered_playbook" else "#F8FAFC"
            card_bg = "#FFFFFF"
            card_alpha = 1.0
            card_border = "#E2E8F0" if template != "numbered_playbook" else "#E5DED3"
            title_col = INK
            sub_col = SUBINK
            body_col = "#334155"
            ex_bg = accent["soft"]
            ex_col = secondary
            footer_col = MUTED
            take_bg = secondary
            take_fg = "#FFFFFF"

        fig, ax = _new_canvas(W, H, bg)

        # Subtle accent frame matching Slide 1
        if template == "numbered_playbook":
            ax.add_patch(mpatches.Rectangle((0, 0), 0.22, H, facecolor=primary, edgecolor="none", zorder=5))
        else:
            ax.add_patch(mpatches.Rectangle((0, H - 0.14), W, 0.14, facecolor=primary, edgecolor="none", zorder=5))

        pad_x = 0.72 if template == "numbered_playbook" else 0.62
        inner_w = W - 2 * pad_x

        # Top bar: slide indicator + domain badge
        top_y = H - 0.68
        _pill(ax, pad_x, top_y - 0.14, 2.55, 0.36, "SLIDE 2 / 2  ·  EXPLAINED",
              primary, "#FFFFFF", fontsize=8.0)
        _pill(ax, W - pad_x - 1.05, top_y - 0.18, 1.05, 0.44, info["badge"],
              card_bg if not is_dark else "#1E293B",
              secondary if not is_dark else "#F8FAFC", fontsize=10.2)

        # Title & subtitle
        title_txt = str(exp.get("title") or "BREAKDOWN: WHAT THIS MEANS").strip().upper()
        sub_txt = str(exp.get("subtitle") or f"Quick notes on the concepts in Slide 1 ({post_data.get('domain', 'Data Engineering')}).").strip()
        is_wide = W >= 11.2
        title_wrap = _wrap(title_txt, 42 if is_wide else 28, max_lines=2)
        title_y = top_y - 0.42
        ax.text(pad_x, title_y, title_wrap, ha="left", va="top",
                fontsize=20.0 if is_wide else 21.0, fontweight="bold",
                color=title_col, linespacing=1.15, zorder=4)
        t_lines = max(1, len(title_wrap.split("\n")))
        sub_y = title_y - 0.46 * t_lines - 0.16
        sub_wrap = _wrap(sub_txt, 82 if is_wide else 62, max_lines=2)
        ax.text(pad_x, sub_y, sub_wrap, ha="left", va="top",
                fontsize=10.0, color=sub_col, linespacing=1.22, zorder=4)
        s_lines = max(1, len(sub_wrap.split("\n")))
        y_top = sub_y - 0.28 * s_lines - 0.26

        # Explanation items (3-5 crisp cards)
        raw_items = [
            it for it in (exp.get("items") or [])
            if isinstance(it, dict) and str(it.get("label", "")).strip() and str(it.get("detail", "")).strip()
        ][:5]
        n = len(raw_items)
        takeaway = str(exp.get("takeaway") or info.get("tagline") or "").strip()
        has_takeaway = bool(takeaway)
        bot_reserve = 1.88 if has_takeaway else 0.92
        avail_h = max(y_top - bot_reserve, 3.0)
        gap = 0.20 if n <= 4 else 0.16
        card_h = (avail_h - gap * (n - 1)) / max(n, 1)

        detail_wrap_w = 96 if is_wide else 60
        ex_wrap_w = 88 if is_wide else 56

        for i, item in enumerate(raw_items):
            cy0 = y_top - i * (card_h + gap) - card_h
            ax.add_patch(
                mpatches.FancyBboxPatch(
                    (pad_x, cy0), inner_w, card_h,
                    boxstyle="round,pad=0.02,rounding_size=0.11",
                    facecolor=card_bg, alpha=card_alpha,
                    edgecolor=card_border, lw=1.0, zorder=2,
                )
            )
            # Left index badge
            badge_s = min(0.52, card_h * 0.40)
            bx = pad_x + 0.26
            by = cy0 + card_h - badge_s - 0.16
            ax.add_patch(
                mpatches.FancyBboxPatch(
                    (bx, by), badge_s, badge_s,
                    boxstyle="round,pad=0.01,rounding_size=0.09",
                    facecolor=primary, edgecolor="none", zorder=3,
                )
            )
            ax.text(bx + badge_s / 2, by + badge_s / 2, f"0{i + 1}",
                    ha="center", va="center", fontsize=10.8,
                    fontweight="bold", color="#FFFFFF", zorder=4)

            tx = bx + badge_s + 0.26
            label = str(item.get("label", "")).strip()
            detail = str(item.get("detail", "")).strip()
            example = str(item.get("example", "")).strip()

            ax.text(tx, by + badge_s / 2, _wrap(label, 58 if is_wide else 40, max_lines=1),
                    ha="left", va="center", fontsize=11.6, fontweight="bold",
                    color=title_col, zorder=4)

            det_y = by - 0.08
            ax.text(tx, det_y, _wrap(detail, detail_wrap_w, max_lines=2 if is_wide else 3),
                    ha="left", va="top", fontsize=9.1, color=body_col,
                    linespacing=1.22, zorder=4)

            if example and card_h >= 1.05:
                ex_h = 0.34 if len(example) <= ex_wrap_w else 0.48
                ex_y = cy0 + 0.12
                ax.add_patch(
                    mpatches.FancyBboxPatch(
                        (tx, ex_y), inner_w - (tx - pad_x) - 0.22, ex_h,
                        boxstyle="round,pad=0.01,rounding_size=0.07",
                        facecolor=ex_bg, alpha=0.88 if is_dark else 1.0,
                        edgecolor="none", zorder=3,
                    )
                )
                ax.text(tx + 0.14, ex_y + ex_h / 2,
                        _wrap(f"Example: {example}", ex_wrap_w, max_lines=2),
                        ha="left", va="center", fontsize=8.0, color=ex_col,
                        fontweight="bold", linespacing=1.18, zorder=4)

        # Bottom takeaway banner
        if has_takeaway:
            th = 0.88
            ty = 0.78
            ax.add_patch(
                mpatches.FancyBboxPatch(
                    (pad_x, ty), inner_w, th,
                    boxstyle="round,pad=0.02,rounding_size=0.11",
                    facecolor=take_bg, edgecolor="none", zorder=3,
                )
            )
            ax.text(pad_x + 0.30, ty + th / 2, "KEY TAKEAWAY:",
                    ha="left", va="center", fontsize=8.5, fontweight="bold",
                    color="#F8FAFC" if is_dark else accent["soft"], zorder=4)
            ax.text(pad_x + 1.82, ty + th / 2,
                    _wrap(takeaway, 72 if is_wide else 52, max_lines=2),
                    ha="left", va="center", fontsize=9.8, fontweight="bold",
                    color=take_fg, linespacing=1.18, zorder=4)

        # Footer
        ax.text(pad_x, 0.34, BRAND_LINE, ha="left", va="center", fontsize=7.8,
                color=footer_col, fontweight="bold", zorder=4)
        hashtags = post_data.get("hashtags") or ""
        if hashtags:
            ax.text(W - pad_x, 0.34, _wrap(hashtags, 56, max_lines=1),
                    ha="right", va="center", fontsize=7.5, color=footer_col, zorder=4)

        _save_fig(fig, output_path, bg)
        print(f"✓ Explanation slide generated (Slide 2): {output_path}")
        return True
    except Exception as e:
        print(f"⚠ Explanation slide render failed: {e}")
        try:
            plt.close("all")
        except Exception:
            pass
        return False


# ── Dispatcher ────────────────────────────────────────────────────────────────

_RENDERERS = {
    "infographic_vertical": _render_infographic_vertical,
    "pipeline_blueprint":   _render_pipeline_blueprint,
    "myth_vs_reality":      _render_myth_vs_reality,
    "numbered_playbook":    _render_numbered_playbook,
    "bento_grid":           _render_bento_grid,
    "spotlight_card":       _render_spotlight_card,
}


def render_infographic(post_data: dict, output_path: str = "post_image.png") -> bool:
    """Render the chosen visual template for `post_data`."""
    try:
        info = _prepare_info(post_data)
        accent = _resolve_accent(post_data)
        template = (post_data.get("visual_template") or "infographic_vertical").strip()
        renderer = _RENDERERS.get(template, _render_infographic_vertical)
        renderer(post_data, info, accent, output_path)
        print(f"✓ Visual generated ({template}, theme={post_data.get('visual_theme', 'domain')}): {output_path}")
        return True
    except Exception as e:
        print(f"⚠ Visual render failed: {e}")
        try:
            plt.close("all")
        except Exception:
            pass
        return False


def get_image_for_post(post_data: dict, output_path: str = "post_image.png") -> bool:
    """Single-image entry point (kept for backward compatibility)."""
    return render_infographic(post_data, output_path=output_path)


def get_images_for_post(
    post_data: dict,
    primary_path: str = "post_image.png",
    secondary_path: str = "post_image_2.png",
) -> list[str]:
    """Render Slide 1, and optionally Slide 2 when explanation_slide is needed.

    Removes any stale `secondary_path` when Slide 2 is not needed so old slides
    are never re-uploaded or committed.
    """
    images: list[str] = []
    if render_infographic(post_data, output_path=primary_path):
        images.append(primary_path)

    if should_render_explanation_slide(post_data):
        if render_explanation_slide(post_data, output_path=secondary_path):
            images.append(secondary_path)
    elif os.path.exists(secondary_path):
        try:
            os.remove(secondary_path)
        except OSError:
            pass

    return images
