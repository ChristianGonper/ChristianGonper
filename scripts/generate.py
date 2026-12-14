#!/usr/bin/env python3
"""Generate minimalist light/dark SVG cards and update README.md & README.es.md.

Zero external dependencies (Python 3.10+ stdlib only).
Data is fetched via GitHub GraphQL API (GITHUB_TOKEN or `gh api graphql`),
saved to data/snapshot.json, and rendered into self-hosted SVGs under assets/.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LANG_ASSETS = ASSETS / "lang"
SNAPSHOT_PATH = ROOT / "data" / "snapshot.json"

OWNER = "ChristianGonper"

CURATED_REPOS = [
    "ilargi",
    "ilargi-info",
    "modelado-control-dron-v2",
    "Helicopter-Blade-Vibration-Analysis",
    "briefing-meteorologico-aeronautico",
]

LANG_COLORS: dict[str, str] = {
    "Python": "#3572A5",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "MATLAB": "#e16737",
}

THEMES: dict[str, dict[str, Any]] = {
    "light": {
        "surface": "#f6f8fa",
        "surface_alt": "#ffffff",
        "edge": "#e4e9ee",
        "text": "#1f2328",
        "muted": "#59636e",
        "subtle": "#8c959f",
        "line": "#dce2e8",
        "track": "#e3e8ed",
        "accent": "#257de0",
        "accent_soft": "#dbeafe",
        "secondary": "#f47230",
        "ramp": ["#d8e6f8", "#9ec5f4", "#5599ea", "#257de0", "#1352a0"],
        "badge_bg": "#eaf2fb",
        "badge_text": "#1757ac",
    },
    "dark": {
        "surface": "#151b23",
        "surface_alt": "#0d1117",
        "edge": "#262c36",
        "text": "#f0f6fc",
        "muted": "#9198a1",
        "subtle": "#656d76",
        "line": "#2a313c",
        "track": "#232a34",
        "accent": "#4493f8",
        "accent_soft": "#17263b",
        "secondary": "#e76624",
        "ramp": ["#172940", "#1b4478", "#2668b8", "#4493f8", "#8bc0fb"],
        "badge_bg": "#17263b",
        "badge_text": "#79b8ff",
    },
}

FONT_SANS = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', "
    "Helvetica, Arial, sans-serif"
)
FONT_MONO = (
    "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"
)

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
    repositories(first: 30, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        description
        url
        homepageUrl
        stargazerCount
        pushedAt
        primaryLanguage {
          name
          color
        }
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""


def fetch_github_data() -> dict[str, Any]:
    """Fetch live profile data via GITHUB_TOKEN, `gh`, or cached snapshot."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        payload = json.dumps(
            {"query": GRAPHQL_QUERY, "variables": {"login": OWNER}}
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "ChristianGonper-profile-generator",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            if "data" in body and body["data"].get("user"):
                return _normalize_user(body["data"]["user"])
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[warn] GraphQL HTTP fetch failed ({exc}); trying gh CLI...")

    try:
        proc = subprocess.run(
            [
                "gh",
                "api",
                "graphql",
                "-f",
                f"login={OWNER}",
                "-f",
                f"query={GRAPHQL_QUERY}",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=20,
        )
        body = json.loads(proc.stdout)
        if "data" in body and body["data"].get("user"):
            return _normalize_user(body["data"]["user"])
    except (subprocess.SubprocessError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"[warn] gh CLI fetch failed ({exc}); falling back to snapshot...")

    if SNAPSHOT_PATH.exists():
        return json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    raise RuntimeError("Could not fetch GitHub data and no snapshot.json exists.")


def _normalize_user(user: dict[str, Any]) -> dict[str, Any]:
    cal = user["contributionsCollection"]["contributionCalendar"]
    weekly_totals = [
        sum(d["contributionCount"] for d in week["contributionDays"])
        for week in cal["weeks"]
    ]
    repos_map: dict[str, dict[str, Any]] = {}
    for node in user["repositories"]["nodes"]:
        repos_map[node["name"]] = {
            "name": node["name"],
            "description": node.get("description") or "",
            "url": node["url"],
            "homepageUrl": node.get("homepageUrl") or "",
            "stars": node.get("stargazerCount", 0),
            "pushedAt": node.get("pushedAt") or "",
            "primaryLanguage": (node.get("primaryLanguage") or {}).get("name"),
            "languages": [
                {"name": edge["node"]["name"], "size": edge["size"]}
                for edge in (node.get("languages") or {}).get("edges", [])
            ],
        }

    return {
        "fetchedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "totalContributions": cal["totalContributions"],
        "totalCommits": user["contributionsCollection"]["totalCommitContributions"],
        "weeklyContributions": weekly_totals[-48:],
        "repos": repos_map,
    }


def fmt_date(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.strptime(iso_str[:10], "%Y-%m-%d")
        return dt.strftime("%b %-d")
    except ValueError:
        return iso_str[:10]


def svg_wrap(width: int, height: int, label: str, body: str) -> str:
    safe_label = escape(label, quote=True)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{safe_label}">\n'
        f"  <title>{escape(label)}</title>\n"
        f"{body}\n"
        f"</svg>\n"
    )


def card_frame(width: int, height: int, theme: dict[str, Any]) -> str:
    return (
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" '
        f'rx="11.5" fill="{theme["surface"]}" stroke="{theme["edge"]}" stroke-width="1"/>'
    )


def render_gap_svg() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1" '
        'viewBox="0 0 1 1"/>\n'
    )


def render_lang_dot(color: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" '
        'viewBox="0 0 10 10">\n'
        f'  <circle cx="5" cy="5" r="4" fill="{color}"/>\n'
        "</svg>\n"
    )


def compute_language_mix(data: dict[str, Any]) -> list[tuple[str, float, str]]:
    """Aggregate Python / TypeScript / MATLAB / JS shares across curated repos."""
    totals: dict[str, int] = {}
    for repo_name in CURATED_REPOS:
        repo = data["repos"].get(repo_name)
        if not repo:
            continue
        for item in repo.get("languages", []):
            lang = item["name"]
            if lang in LANG_COLORS:
                totals[lang] = totals.get(lang, 0) + int(item["size"])
    grand = sum(totals.values()) or 1
    ordered = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    return [
        (lang, (size / grand) * 100.0, LANG_COLORS[lang])
        for lang, size in ordered
    ]


def render_overview_focus(data: dict[str, Any], theme: dict[str, Any]) -> str:
    w, h = 400, 196
    langs = compute_language_mix(data)
    parts = [card_frame(w, h, theme)]

    # Header kicker
    parts.append(
        f'  <text x="20" y="28" fill="{theme["muted"]}" font-family="{FONT_MONO}" '
        f'font-size="10" font-weight="600" letter-spacing="0.08em">ENGINEERING FOCUS</text>'
    )
    parts.append(
        f'  <text x="380" y="28" text-anchor="end" fill="{theme["subtle"]}" '
        f'font-family="{FONT_MONO}" font-size="10">BSc AEROSPACE</text>'
    )

    # Segmented language bar (reserve gaps & minimum width so <1% languages remain visible)
    bar_x, bar_y, bar_w, bar_h = 20, 42, 360, 7
    gap_w = 2.0
    usable_w = bar_w - gap_w * max(0, len(langs) - 1)
    min_seg = 6.0
    raw_widths = [max(min_seg, (pct / 100.0) * usable_w) for _, pct, _ in langs]
    scale = usable_w / sum(raw_widths) if raw_widths else 1.0
    seg_widths = [rw * scale for rw in raw_widths]

    parts.append(
        f'  <clipPath id="focus-bar"><rect x="{bar_x}" y="{bar_y}" '
        f'width="{bar_w}" height="{bar_h}" rx="3.5"/></clipPath>'
    )
    parts.append('  <g clip-path="url(#focus-bar)">')
    cur_x = float(bar_x)
    for (_lang, _pct, color), seg_w in zip(langs, seg_widths):
        parts.append(
            f'    <rect x="{cur_x:.1f}" y="{bar_y}" width="{seg_w:.1f}" '
            f'height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w + gap_w
    parts.append("  </g>")

    # Compact language legend
    leg_x = 20.0
    for lang, pct, color in langs:
        pct_str = f"{pct:.0f}%" if pct >= 1.0 else "<1%"
        label = f"{lang} {pct_str}"
        parts.append(f'  <circle cx="{leg_x + 3.5:.1f}" cy="62" r="3" fill="{color}"/>')
        parts.append(
            f'  <text x="{leg_x + 10:.1f}" y="65.5" fill="{theme["muted"]}" '
            f'font-family="{FONT_SANS}" font-size="10.5">{escape(label)}</text>'
        )
        leg_x += len(label) * 6.0 + 18.0

    # Hairline divider
    parts.append(
        f'  <line x1="20" y1="79" x2="380" y2="79" stroke="{theme["line"]}" stroke-width="1"/>'
    )

    # 4 clean domain rows
    domains = [
        ("Flight dynamics & 6DOF", "Python · MATLAB"),
        ("Neural & classical control", "MLP · GRU · LSTM · PD"),
        ("Lunar & orbital geometry", "SPICE · LRO/LOLA"),
        ("Scientific & aviation web", "React · Three.js · ERA5"),
    ]
    for i, (left, right) in enumerate(domains):
        y = 101 + i * 24
        parts.append(
            f'  <text x="20" y="{y}" fill="{theme["text"]}" font-family="{FONT_SANS}" '
            f'font-size="12" font-weight="500">{escape(left)}</text>'
        )
        parts.append(
            f'  <text x="380" y="{y}" text-anchor="end" fill="{theme["muted"]}" '
            f'font-family="{FONT_MONO}" font-size="10.5">{escape(right)}</text>'
        )

    alt = (
        "Engineering focus: Flight dynamics and 6DOF simulation (Python, MATLAB), "
        "neural and classical control (MLP, GRU, LSTM, PD), lunar and orbital geometry "
        "(SPICE, LRO/LOLA), and scientific web applications (React, Three.js, ERA5)."
    )
    return svg_wrap(w, h, alt, "\n".join(parts))


def render_overview_activity(data: dict[str, Any], theme: dict[str, Any]) -> str:
    w, h = 400, 196
    total = data.get("totalContributions", 0)
    weekly = data.get("weeklyContributions", []) or [0] * 48
    max_w = max(weekly) or 1

    parts = [card_frame(w, h, theme)]

    # Header
    parts.append(
        f'  <text x="20" y="28" fill="{theme["muted"]}" font-family="{FONT_MONO}" '
        f'font-size="10" font-weight="600" letter-spacing="0.08em">ACTIVITY &amp; MILESTONES</text>'
    )
    parts.append(
        f'  <text x="380" y="28" text-anchor="end" fill="{theme["muted"]}" '
        f'font-family="{FONT_MONO}" font-size="10">{total:,} / 12m</text>'
    )

    # Weekly activity bars (48 weeks)
    chart_x, chart_y, chart_w, chart_h = 20, 42, 360, 32
    n = len(weekly)
    gap = 2.0
    bar_w = (chart_w - gap * (n - 1)) / n
    ramp = theme["ramp"]

    # Baseline
    parts.append(
        f'  <line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" '
        f'y2="{chart_y + chart_h}" stroke="{theme["line"]}" stroke-width="1"/>'
    )

    for i, val in enumerate(weekly):
        bx = chart_x + i * (bar_w + gap)
        if val <= 0:
            parts.append(
                f'  <rect x="{bx:.2f}" y="{chart_y + chart_h - 1.5:.2f}" '
                f'width="{bar_w:.2f}" height="1.5" rx="0.75" fill="{theme["track"]}"/>'
            )
        else:
            ratio = val / max_w
            bh = max(3.0, ratio * (chart_h - 2))
            level = min(len(ramp) - 1, int(ratio * len(ramp)))
            parts.append(
                f'  <rect x="{bx:.2f}" y="{chart_y + chart_h - bh:.2f}" '
                f'width="{bar_w:.2f}" height="{bh:.2f}" rx="1.2" fill="{ramp[level]}"/>'
            )

    # Hairline divider
    parts.append(
        f'  <line x1="20" y1="88" x2="380" y2="88" stroke="{theme["line"]}" stroke-width="1"/>'
    )

    # Milestones
    milestones = [
        ("2026", "NASA Space Apps · Global Nominee", "ILARGI"),
        ("2026", "Extraordinary Degree Award · ULe", "Aerospace"),
        ("2026", "EIIIA Prototype Competition", "SkyBrief"),
    ]
    for i, (year, title, tag) in enumerate(milestones):
        y = 113 + i * 28
        parts.append(
            f'  <circle cx="24" cy="{y - 4}" r="2.5" fill="{theme["accent"]}"/>'
        )
        parts.append(
            f'  <text x="34" y="{y}" fill="{theme["subtle"]}" font-family="{FONT_MONO}" '
            f'font-size="10.5">{year}</text>'
        )
        parts.append(
            f'  <text x="72" y="{y}" fill="{theme["text"]}" font-family="{FONT_SANS}" '
            f'font-size="11.8" font-weight="500">{escape(title)}</text>'
        )
        parts.append(
            f'  <text x="380" y="{y}" text-anchor="end" fill="{theme["muted"]}" '
            f'font-family="{FONT_MONO}" font-size="10">{escape(tag)}</text>'
        )

    alt = (
        f"GitHub activity and milestones: {total:,} contributions in the last 12 months. "
        "Milestones: NASA Space Apps 2026 Global Nominee (ILARGI), Extraordinary End-of-Degree "
        "Award at University of León, and EIIIA Prototype Competition (SkyBrief)."
    )
    return svg_wrap(w, h, alt, "\n".join(parts))


def _mini_graphic_ilargi(theme: dict[str, Any]) -> str:
    """Minimalist lunar terminator & Sun-Moon-Earth geometry diagram."""
    x0, y0 = 590, 18
    return f"""  <g transform="translate({x0},{y0})">
    <rect x="0" y="0" width="198" height="96" rx="8" fill="{theme['surface_alt']}" stroke="{theme['line']}" stroke-width="1"/>
    <!-- Subtle coordinate crosshairs -->
    <line x1="12" y1="46" x2="186" y2="46" stroke="{theme['line']}" stroke-width="0.75" stroke-dasharray="2 3"/>
    <line x1="99" y1="12" x2="99" y2="76" stroke="{theme['line']}" stroke-width="0.75" stroke-dasharray="2 3"/>
    <!-- Sun rays (left) -->
    <line x1="20" y1="35" x2="48" y2="35" stroke="{theme['secondary']}" stroke-width="1.2" opacity="0.85"/>
    <line x1="16" y1="46" x2="48" y2="46" stroke="{theme['secondary']}" stroke-width="1.2" opacity="0.85"/>
    <line x1="20" y1="57" x2="48" y2="57" stroke="{theme['secondary']}" stroke-width="1.2" opacity="0.85"/>
    <!-- Moon disc & terminator -->
    <circle cx="99" cy="46" r="23" fill="{theme['track']}" stroke="{theme['muted']}" stroke-width="1.2"/>
    <path d="M 99 23 A 23 23 0 0 0 99 69 A 10 23 0 0 1 99 23 Z" fill="{theme['accent']}" opacity="0.24"/>
    <path d="M 99 23 A 10 23 0 0 1 99 69" fill="none" stroke="{theme['accent']}" stroke-width="1.4"/>
    <!-- South pole landing site marker -->
    <circle cx="104" cy="66" r="2.5" fill="{theme['accent']}"/>
    <!-- Earth LOS vector -->
    <line x1="106.5" y1="65" x2="174" y2="35" stroke="{theme['accent']}" stroke-width="1.1" stroke-dasharray="3 2.5"/>
    <circle cx="176" cy="34" r="4.5" fill="none" stroke="{theme['accent']}" stroke-width="1.3"/>
    <circle cx="176" cy="34" r="1.5" fill="{theme['accent']}"/>
    <!-- Labels -->
    <text x="14" y="18" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="8.5">SOLAR</text>
    <text x="184" y="18" text-anchor="end" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="8.5">EARTH LOS</text>
    <text x="99" y="88" text-anchor="middle" fill="{theme['muted']}" font-family="{FONT_MONO}" font-size="8.5">SPICE · LRO/LOLA</text>
  </g>"""


def _mini_graphic_quadcopter(theme: dict[str, Any]) -> str:
    """Minimalist reference vs neural trajectory tracking curve."""
    x0, y0 = 590, 18
    return f"""  <g transform="translate({x0},{y0})">
    <rect x="0" y="0" width="198" height="96" rx="8" fill="{theme['surface_alt']}" stroke="{theme['line']}" stroke-width="1"/>
    <!-- Subtle grid -->
    <line x1="16" y1="30" x2="182" y2="30" stroke="{theme['line']}" stroke-width="0.75"/>
    <line x1="16" y1="52" x2="182" y2="52" stroke="{theme['line']}" stroke-width="0.75"/>
    <line x1="16" y1="74" x2="182" y2="74" stroke="{theme['line']}" stroke-width="0.75"/>
    <!-- Reference trajectory (dashed) -->
    <path d="M 18 66 C 48 66, 54 26, 86 26 C 118 26, 124 68, 154 68 C 168 68, 174 44, 182 38"
          fill="none" stroke="{theme['subtle']}" stroke-width="1.2" stroke-dasharray="3 3"/>
    <!-- MLP tracked trajectory (solid accent) -->
    <path d="M 18 66 C 49 65, 55 28, 86 27.5 C 117 27, 125 66.5, 154 66.5 C 168 66.5, 174 45, 182 39"
          fill="none" stroke="{theme['accent']}" stroke-width="1.8" stroke-linecap="round"/>
    <!-- Classical PD trace (subtle secondary) -->
    <path d="M 18 66 C 46 68, 56 22, 86 24 C 120 26, 122 72, 154 71 C 169 70, 175 47, 182 42"
          fill="none" stroke="{theme['secondary']}" stroke-width="1.1" opacity="0.75" stroke-linecap="round"/>
    <!-- Legend -->
    <text x="14" y="18" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="8.5">6DOF TRACKING</text>
    <text x="184" y="18" text-anchor="end" fill="{theme['accent']}" font-family="{FONT_MONO}" font-size="8.5">MLP</text>
    <text x="160" y="18" text-anchor="end" fill="{theme['secondary']}" font-family="{FONT_MONO}" font-size="8.5">PD</text>
    <text x="99" y="88" text-anchor="middle" fill="{theme['muted']}" font-family="{FONT_MONO}" font-size="8.5">23 TEST · 10 OOD SCENARIOS</text>
  </g>"""


def _mini_graphic_skybrief(theme: dict[str, Any]) -> str:
    """Minimalist aviation vertical route profile with icing/shear layer."""
    x0, y0 = 590, 18
    return f"""  <g transform="translate({x0},{y0})">
    <rect x="0" y="0" width="198" height="96" rx="8" fill="{theme['surface_alt']}" stroke="{theme['line']}" stroke-width="1"/>
    <!-- Flight levels -->
    <line x1="36" y1="26" x2="184" y2="26" stroke="{theme['line']}" stroke-width="0.75"/>
    <line x1="36" y1="48" x2="184" y2="48" stroke="{theme['line']}" stroke-width="0.75"/>
    <line x1="36" y1="70" x2="184" y2="70" stroke="{theme['line']}" stroke-width="0.75"/>
    <text x="12" y="29" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="7.5">FL300</text>
    <text x="12" y="51" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="7.5">FL180</text>
    <text x="12" y="73" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="7.5">FL060</text>
    <!-- Icing / hazard band -->
    <rect x="78" y="42" width="66" height="16" rx="3" fill="{theme['secondary']}" opacity="0.16" stroke="{theme['secondary']}" stroke-width="0.9" stroke-dasharray="2 2"/>
    <!-- Terrain silhouette -->
    <path d="M 36 74 L 58 68 L 76 72 L 106 60 L 128 65 L 154 71 L 184 74 Z" fill="{theme['track']}"/>
    <!-- Flight route profile -->
    <path d="M 40 72 L 66 32 L 152 32 L 180 72" fill="none" stroke="{theme['accent']}" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>
    <circle cx="40" cy="72" r="2.5" fill="{theme['accent']}"/>
    <circle cx="180" cy="72" r="2.5" fill="{theme['accent']}"/>
    <!-- Labels -->
    <text x="184" y="18" text-anchor="end" fill="{theme['subtle']}" font-family="{FONT_MONO}" font-size="8.5">WGS84 PROFILE</text>
    <text x="111" y="88" text-anchor="middle" fill="{theme['muted']}" font-family="{FONT_MONO}" font-size="8.5">METAR · TAF · ERA5</text>
  </g>"""


def render_project_card(
    data: dict[str, Any],
    theme: dict[str, Any],
    *,
    repo_name: str,
    title: str,
    badge: str,
    line1: str,
    line2: str,
    stack_label: str,
    graphic_svg: str,
) -> str:
    w, h = 808, 132
    repo = data["repos"].get(repo_name, {})
    stars = repo.get("stars", 0)
    pushed = fmt_date(repo.get("pushedAt", ""))
    primary_lang = repo.get("primaryLanguage") or "Python"
    lang_color = LANG_COLORS.get(primary_lang, theme["accent"])

    parts = [card_frame(w, h, theme)]

    # Title
    parts.append(
        f'  <text x="22" y="34" fill="{theme["text"]}" font-family="{FONT_SANS}" '
        f'font-size="16" font-weight="600">{escape(title)}</text>'
    )

    # Subtle pill badge
    badge_w = max(72, len(badge) * 6.4 + 18)
    badge_x = 570 - badge_w
    parts.append(
        f'  <rect x="{badge_x:.1f}" y="19" width="{badge_w:.1f}" height="20" rx="10" '
        f'fill="{theme["badge_bg"]}"/>'
    )
    parts.append(
        f'  <text x="{badge_x + badge_w / 2:.1f}" y="32.5" text-anchor="middle" '
        f'fill="{theme["badge_text"]}" font-family="{FONT_MONO}" font-size="9.5" '
        f'font-weight="600">{escape(badge)}</text>'
    )

    # 2-line crisp description
    parts.append(
        f'  <text x="22" y="59" fill="{theme["muted"]}" font-family="{FONT_SANS}" '
        f'font-size="12.5">{escape(line1)}</text>'
    )
    parts.append(
        f'  <text x="22" y="78" fill="{theme["muted"]}" font-family="{FONT_SANS}" '
        f'font-size="12.5">{escape(line2)}</text>'
    )

    # Bottom metadata bar
    meta_y = 110
    parts.append(f'  <circle cx="26" cy="{meta_y - 3.5}" r="4" fill="{lang_color}"/>')
    meta_bits = [stack_label]
    if pushed:
        meta_bits.append(f"Updated {pushed}")
    if stars > 0:
        meta_bits.append(f"★ {stars}")
    meta_str = "  ·  ".join(meta_bits)
    parts.append(
        f'  <text x="36" y="{meta_y}" fill="{theme["subtle"]}" font-family="{FONT_MONO}" '
        f'font-size="10.5">{escape(meta_str)}</text>'
    )

    # Right-hand mini technical graphic
    parts.append(graphic_svg)

    alt = f"{title} ({badge}): {line1} {line2} {meta_str}."
    return svg_wrap(w, h, alt, "\n".join(parts))


def render_link_card(
    theme: dict[str, Any],
    *,
    kicker: str,
    title: str,
    line1: str,
    line2: str,
    pill: str,
) -> str:
    w, h = 400, 108
    parts = [card_frame(w, h, theme)]

    parts.append(
        f'  <text x="20" y="26" fill="{theme["muted"]}" font-family="{FONT_MONO}" '
        f'font-size="9.5" font-weight="600" letter-spacing="0.08em">{escape(kicker)}</text>'
    )

    pill_w = max(46, len(pill) * 6.4 + 16)
    pill_x = 380 - pill_w
    parts.append(
        f'  <rect x="{pill_x:.1f}" y="13" width="{pill_w:.1f}" height="19" rx="9.5" '
        f'fill="{theme["badge_bg"]}"/>'
    )
    parts.append(
        f'  <text x="{pill_x + pill_w / 2:.1f}" y="26" text-anchor="middle" '
        f'fill="{theme["badge_text"]}" font-family="{FONT_MONO}" font-size="9.5" '
        f'font-weight="600">{escape(pill)}</text>'
    )

    parts.append(
        f'  <text x="20" y="51" fill="{theme["text"]}" font-family="{FONT_SANS}" '
        f'font-size="14" font-weight="600">{escape(title)}</text>'
    )
    parts.append(
        f'  <text x="20" y="72" fill="{theme["muted"]}" font-family="{FONT_SANS}" '
        f'font-size="12">{escape(line1)}</text>'
    )
    parts.append(
        f'  <text x="20" y="89" fill="{theme["muted"]}" font-family="{FONT_SANS}" '
        f'font-size="12">{escape(line2)}</text>'
    )

    alt = f"{title} ({pill}): {line1} {line2}"
    return svg_wrap(w, h, alt, "\n".join(parts))


def picture_half(light_src: str, dark_src: str, alt: str) -> str:
    safe_alt = escape(alt, quote=True)
    return (
        f'<picture>'
        f'<source media="not all and (min-width: 1100px)" srcset="assets/gap.svg" width="0">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark_src}" width="49.55%">'
        f'<img src="{light_src}" width="49.55%" alt="">'
        f'</picture>'
        f'<picture>'
        f'<source media="(min-width: 1100px)" srcset="assets/gap.svg" width="0">'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark_src}" width="100%">'
        f'<img src="{light_src}" width="100%" alt="{safe_alt}">'
        f'</picture>'
    )


def picture_full(light_src: str, dark_src: str, alt: str) -> str:
    safe_alt = escape(alt, quote=True)
    return (
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="{dark_src}" width="100%">'
        f'<img src="{light_src}" width="100%" alt="{safe_alt}">'
        f'</picture>'
    )


GAP_HTML = (
    '<picture>'
    '<source media="(min-width: 1100px)" srcset="assets/gap.svg" width="0.8%">'
    '<img src="assets/gap.svg" width="0" alt="">'
    '</picture>'
)


def build_overview_block(data: dict[str, Any], lang: str) -> str:
    total = data.get("totalContributions", 0)
    if lang == "es":
        alt_focus = (
            "Áreas de ingeniería: dinámica de vuelo y simulación 6DOF, control neuronal y clásico, "
            "geometría lunar y orbital, y aplicaciones web científicas."
        )
        alt_act = (
            f"Actividad e hitos: {total:,} contribuciones en los últimos 12 meses. "
            "Global Nominee NASA Space Apps 2026, Premio Extraordinario ULe, EIIIA Prototype Competition."
        )
    else:
        alt_focus = (
            "Engineering focus: flight dynamics and 6DOF simulation, neural and classical control, "
            "lunar and orbital geometry, and scientific web applications."
        )
        alt_act = (
            f"Activity and milestones: {total:,} contributions in the last 12 months. "
            "NASA Space Apps 2026 Global Nominee, Extraordinary Degree Award ULe, EIIIA Prototype Competition."
        )
    return (
        "<p>\n"
        + picture_half("assets/overview-focus-light.svg", "assets/overview-focus-dark.svg", alt_focus)
        + GAP_HTML
        + "<!--\n-->"
        + picture_half("assets/overview-activity-light.svg", "assets/overview-activity-dark.svg", alt_act)
        + "\n</p>"
    )


def build_featured_block(lang: str) -> str:
    heading = "### Proyectos destacados" if lang == "es" else "### Selected projects"
    if lang == "es":
        alts = (
            "ILARGI: explorador interactivo de lugares de aterrizaje lunar con efemérides SPICE y datos LRO/LOLA. Global Nominee NASA Space Apps 2026.",
            "Control neuronal de un cuadricóptero 6DOF: simulador y comparación reproducible entre PD, MLP, GRU y LSTM.",
            "SkyBrief: briefing meteorológico aeronáutico para Europa con METAR/TAF, mapas ERA5 y perfiles verticales WGS84.",
        )
    else:
        alts = (
            "ILARGI: interactive lunar landing site explorer built with SPICE ephemerides and LRO/LOLA terrain data. NASA Space Apps 2026 Global Nominee.",
            "Quadcopter 6DOF & Neural Control: reproducible flight simulator comparing PD, MLP, GRU and LSTM trajectory tracking.",
            "SkyBrief: European aviation weather briefing with live METAR/TAF, Copernicus ERA5 synoptic maps and WGS84 vertical profiles.",
        )
    cards = [
        ("https://github.com/ChristianGonper/ilargi", "assets/project-ilargi", alts[0]),
        ("https://github.com/ChristianGonper/modelado-control-dron-v2", "assets/project-quadcopter", alts[1]),
        ("https://github.com/ChristianGonper/briefing-meteorologico-aeronautico", "assets/project-skybrief", alts[2]),
    ]
    lines = [heading, "", "<p>"]
    for idx, (href, base, alt) in enumerate(cards):
        suffix = "<br>" if idx < len(cards) - 1 else ""
        lines.append(
            f'<a href="{href}">{picture_full(f"{base}-light.svg", f"{base}-dark.svg", alt)}</a>{suffix}'
        )
    lines.append("</p>")
    return "\n".join(lines)


def build_links_block(lang: str) -> str:
    if lang == "es":
        heading = "### Demos y memoria"
        ilargi_url = "https://christiangonper.github.io/ilargi-info/?lang=es"
        thesis_url = "https://github.com/ChristianGonper/modelado-control-dron-v2/blob/main/site/assets/reports/TFG_Report_en.pdf"
        alt_info = "ILARGI Showcase (ilargi-info): recorrido visual del proyecto y acceso a la aplicación en vivo."
        alt_thesis = "Memoria del TFG en inglés (PDF): control neuronal de un cuadricóptero 6DOF."
        extra = (
            "<sub>También disponible: "
            "[Probar ILARGI](https://ilargi.pages.dev/) · "
            "[Web del TFG](https://christiangonper.github.io/modelado-control-dron-v2/) · "
            "[Memoria en español (PDF)](https://github.com/ChristianGonper/modelado-control-dron-v2/blob/main/site/assets/reports/TFG_Memoria_es.pdf)"
            "</sub>"
        )
    else:
        heading = "### Showcase & thesis"
        ilargi_url = "https://christiangonper.github.io/ilargi-info/"
        thesis_url = "https://github.com/ChristianGonper/modelado-control-dron-v2/blob/main/site/assets/reports/TFG_Report_en.pdf"
        alt_info = "ILARGI Showcase (ilargi-info): visual walkthrough of the lunar explorer, methodology and live app."
        alt_thesis = "BSc Thesis in English (PDF): neural position control of a 6DOF quadcopter."
        extra = (
            "<sub>Also available: "
            "[Try ILARGI live](https://ilargi.pages.dev/) · "
            "[Thesis website](https://christiangonper.github.io/modelado-control-dron-v2/en/) · "
            "[Spanish thesis (PDF)](https://github.com/ChristianGonper/modelado-control-dron-v2/blob/main/site/assets/reports/TFG_Memoria_es.pdf)"
            "</sub>"
        )
    return (
        f"{heading}\n\n"
        "<p>\n"
        f'<a href="{ilargi_url}">'
        + picture_half("assets/link-ilargi-info-light.svg", "assets/link-ilargi-info-dark.svg", alt_info)
        + "</a>"
        + GAP_HTML
        + "<!--\n-->"
        f'<a href="{thesis_url}">'
        + picture_half("assets/link-thesis-en-light.svg", "assets/link-thesis-en-dark.svg", alt_thesis)
        + "</a>\n"
        "</p>\n\n"
        + extra
    )


def _repo_cell_item(data: dict[str, Any], repo_name: str) -> str:
    repo = data["repos"].get(repo_name, {})
    lang = (repo.get("primaryLanguage") or "python").lower()
    if lang not in {"python", "typescript", "javascript", "matlab"}:
        lang = "python"
    stars = repo.get("stars", 0)
    star_txt = f"&nbsp;★&nbsp;{stars}" if stars > 0 else ""
    url = f"https://github.com/{OWNER}/{repo_name}"
    return (
        f'<img src="assets/lang/{lang}.svg" width="10" height="10" alt=""> '
        f'<a href="{url}">{repo_name}</a>{star_txt}'
    )


def build_repos_block(data: dict[str, Any], lang: str) -> str:
    if lang == "es":
        heading = "### Repositorios"
        cols = [
            ("Espacio", ["ilargi", "ilargi-info"]),
            ("Dinámica de vuelo y control", ["modelado-control-dron-v2", "Helicopter-Blade-Vibration-Analysis"]),
            ("Meteorología aeronáutica", ["briefing-meteorologico-aeronautico"]),
        ]
    else:
        heading = "### Repositories"
        cols = [
            ("Space", ["ilargi", "ilargi-info"]),
            ("Flight dynamics & control", ["modelado-control-dron-v2", "Helicopter-Blade-Vibration-Analysis"]),
            ("Aviation weather", ["briefing-meteorologico-aeronautico"]),
        ]

    headers = "\n".join(f'<th width="1000" align="left">{escape(c[0])}</th>' for c in cols)
    cells = "\n".join(
        '<td valign="top">' + "<br>".join(_repo_cell_item(data, r) for r in c[1]) + "</td>"
        for c in cols
    )
    return (
        f"{heading}\n\n"
        "<table>\n"
        "<tr>\n"
        f"{headers}\n"
        "</tr>\n"
        "<tr>\n"
        f"{cells}\n"
        "</tr>\n"
        "</table>"
    )


def replace_section(content: str, name: str, replacement: str) -> str:
    pattern = re.compile(
        rf"(<!-- profile:{re.escape(name)}:start -->).*?(<!-- profile:{re.escape(name)}:end -->)",
        re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Missing marker <!-- profile:{name}:start/end -->")
    return pattern.sub(rf"\1\n{replacement}\n\2", content, count=1)


def generate_assets(data: dict[str, Any]) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    LANG_ASSETS.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)

    SNAPSHOT_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    (ASSETS / "gap.svg").write_text(render_gap_svg(), encoding="utf-8")

    for lang_name, color in LANG_COLORS.items():
        (LANG_ASSETS / f"{lang_name.lower()}.svg").write_text(
            render_lang_dot(color), encoding="utf-8"
        )

    for mode, theme in THEMES.items():
        (ASSETS / f"overview-focus-{mode}.svg").write_text(
            render_overview_focus(data, theme), encoding="utf-8"
        )
        (ASSETS / f"overview-activity-{mode}.svg").write_text(
            render_overview_activity(data, theme), encoding="utf-8"
        )

        (ASSETS / f"project-ilargi-{mode}.svg").write_text(
            render_project_card(
                data,
                theme,
                repo_name="ilargi",
                title="ILARGI · Lunar landing site explorer",
                badge="NASA Space Apps · Global Nominee",
                line1="Compares lunar landing sites and dates by solar illumination and direct",
                line2="Earth visibility using SPICE ephemerides, LRO/LOLA terrain and Three.js.",
                stack_label="Python · TypeScript · SPICE",
                graphic_svg=_mini_graphic_ilargi(theme),
            ),
            encoding="utf-8",
        )
        (ASSETS / f"project-quadcopter-{mode}.svg").write_text(
            render_project_card(
                data,
                theme,
                repo_name="modelado-control-dron-v2",
                title="Quadcopter 6DOF & Neural Control",
                badge="BSc Thesis · ULe",
                line1="Reproducible 6DOF simulator comparing classical PD and imitation-learned",
                line2="MLP, GRU and LSTM position controllers across 33 flight scenarios.",
                stack_label="Python · PyTorch · 6DOF",
                graphic_svg=_mini_graphic_quadcopter(theme),
            ),
            encoding="utf-8",
        )
        (ASSETS / f"project-skybrief-{mode}.svg").write_text(
            render_project_card(
                data,
                theme,
                repo_name="briefing-meteorologico-aeronautico",
                title="SkyBrief · European aviation weather",
                badge="EIIIA Prototype",
                line1="Flight weather briefing combining live METAR/TAF, Copernicus ERA5 maps",
                line2="and WGS84 vertical route profiles with icing and wind-shear indicators.",
                stack_label="TypeScript · Python · ERA5",
                graphic_svg=_mini_graphic_skybrief(theme),
            ),
            encoding="utf-8",
        )

        (ASSETS / f"link-ilargi-info-{mode}.svg").write_text(
            render_link_card(
                theme,
                kicker="PROJECT SHOWCASE",
                title="ILARGI · Project overview",
                line1="Visual walkthrough, methodology and direct access",
                line2="to the lunar landing site explorer.",
                pill="ilargi-info ↗",
            ),
            encoding="utf-8",
        )
        (ASSETS / f"link-thesis-en-{mode}.svg").write_text(
            render_link_card(
                theme,
                kicker="BSC THESIS REPORT",
                title="Neural control of a 6DOF quadcopter",
                line1="Full English thesis PDF: physical model, protocol,",
                line2="in-distribution & OOD results and limitations.",
                pill="PDF · EN ↗",
            ),
            encoding="utf-8",
        )


def update_readme(path: Path, data: dict[str, Any], lang: str) -> None:
    text = path.read_text(encoding="utf-8")
    text = replace_section(text, "overview", build_overview_block(data, lang))
    text = replace_section(text, "featured", build_featured_block(lang))
    text = replace_section(text, "links", build_links_block(lang))
    text = replace_section(text, "repos", build_repos_block(data, lang))
    path.write_text(text, encoding="utf-8")


def main() -> None:
    data = fetch_github_data()
    generate_assets(data)
    update_readme(ROOT / "README.md", data, "en")
    update_readme(ROOT / "README.es.md", data, "es")
    print(f"Generated SVG assets and updated READMEs ({data['totalContributions']} contributions).")


if __name__ == "__main__":
    main()
