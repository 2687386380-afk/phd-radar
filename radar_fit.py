"""Transparent structural school-fit axes for Grad & PhD Radar.

Red line: nothing in this module is a ranking, an admission statistic or an
academic metric.  Every axis is a pure function of the structural labels that
already live in :mod:`radar_data` (documented program length, degree type, the
coarse research / internship flags, track tags and region).  The weights are
supplied by the user in the UI; this module never hardcodes a weight, a score
or a ranking.
"""

from __future__ import annotations

import radar_data as data

# Documented-length signals feeding the "2-year + internship room" axis.
LENGTH_TWO_YEARS = 1.0
LENGTH_ONE_YEAR = 0.0
LENGTH_UNSPECIFIED = 0.5

# The two-year axis blends the documented length with the internship flag.
LENGTH_SHARE = 0.5
INTERNSHIP_SHARE = 0.5

# The PhD axis blends "offers a doctorate" with "how research-heavy the
# catalogue is".
PHD_SHARE = 0.5
RESEARCH_SHARE = 0.5

AI_ML_TRACK = "ai-ml"
SYSTEMS_TRACK = "ml-systems"
EUROPE_REGION = "europe"

FIT_AXES = [
    {
        "id": "two_year",
        "label_en": "Prefer 2-year + internship room",
        "label_zh": "偏爱 2 年制 · 留实习空间",
        "short_en": "2yr+intern",
        "short_zh": "两年制实习",
        "hint_en": "Non-PhD programs only: a documented 2-year length scores 1, "
                   "a documented 1-year length scores 0, an unspecified length "
                   "scores 0.5; blended 50/50 with the internship-friendly flag.",
        "hint_zh": "只看非博士项目：学制标注 2 年记 1 分、标注 1 年记 0 分、未标注记 0.5 分，"
                   "再与「适合实习」标签各占一半。",
    },
    {
        "id": "phd_research",
        "label_en": "Prefer research-heavy PhD",
        "label_zh": "偏爱 PhD 科研导向",
        "short_en": "PhD research",
        "short_zh": "PhD 科研",
        "hint_en": "Half for offering a doctorate, half for the share of "
                   "programs tagged research-heavy.",
        "hint_zh": "一半看是否开设博士项目，一半看全部项目中「偏研究」标签的占比。",
    },
    {
        "id": "ai_ml",
        "label_en": "AI & ML coverage",
        "label_zh": "AI & ML 覆盖",
        "short_en": "AI & ML",
        "short_zh": "AI & ML",
        "hint_en": "Share of the school's programs tagged with the AI / ML track.",
        "hint_zh": "该校项目中带 AI / ML 方向标签的比例。",
    },
    {
        "id": "systems",
        "label_en": "Systems & Infra coverage",
        "label_zh": "Systems & Infra 覆盖",
        "short_en": "Systems",
        "short_zh": "Systems",
        "hint_en": "Share of the school's programs tagged with the ML Systems "
                   "& Infra track.",
        "hint_zh": "该校项目中带 ML 系统与基础设施方向标签的比例。",
    },
    {
        "id": "region",
        "label_en": "Region: North America <-> Europe",
        "label_zh": "地区偏好：北美 ↔ 欧洲",
        "short_en": "Europe",
        "short_zh": "欧洲",
        "hint_en": "The axis value is 1 for a European school and 0 for a North "
                   "American one. A centred slider ignores region; left favours "
                   "North America, right favours Europe, and the further it "
                   "moves the more weight the axis carries.",
        "hint_zh": "维度值为 1 表示欧洲院校、0 表示北美院校。滑块居中表示不考虑地区；"
                   "偏左只给北美加分，偏右只给欧洲加分，偏离越远权重越大。",
    },
]

FIT_AXIS_IDS = [axis["id"] for axis in FIT_AXES]


def _programs(school: dict) -> list[dict]:
    return list((school or {}).get("programs") or [])


def _terminal_programs(school: dict) -> list[dict]:
    return [program for program in _programs(school) if program.get("degree") != "PhD"]


def _length_signal(program: dict) -> float:
    length = program.get("length_years")
    if length == 2:
        return LENGTH_TWO_YEARS
    if length == 1:
        return LENGTH_ONE_YEAR
    return LENGTH_UNSPECIFIED


def _two_year_axis(school: dict) -> float:
    programs = _terminal_programs(school)
    if not programs:
        return 0.0
    total = 0.0
    for program in programs:
        internship = 1.0 if program.get("internship_friendly") else 0.0
        total += LENGTH_SHARE * _length_signal(program) + INTERNSHIP_SHARE * internship
    return total / len(programs)


def _phd_research_axis(school: dict) -> float:
    programs = _programs(school)
    if not programs:
        return 0.0
    has_phd = 1.0 if any(program.get("degree") == "PhD" for program in programs) else 0.0
    research = sum(1 for program in programs if program.get("research_oriented"))
    return PHD_SHARE * has_phd + RESEARCH_SHARE * (research / len(programs))


def _track_coverage_axis(school: dict, track_id: str) -> float:
    programs = _programs(school)
    if not programs:
        return 0.0
    covered = sum(1 for program in programs if track_id in (program.get("tracks") or []))
    return covered / len(programs)


def _region_axis(school: dict) -> float:
    return 1.0 if (school or {}).get("region") == EUROPE_REGION else 0.0


def school_axes(school: dict) -> dict:
    """Return the five structural axis values (each in [0, 1]) for one school."""
    return {
        "two_year": round(_two_year_axis(school), 4),
        "phd_research": round(_phd_research_axis(school), 4),
        "ai_ml": round(_track_coverage_axis(school, AI_ML_TRACK), 4),
        "systems": round(_track_coverage_axis(school, SYSTEMS_TRACK), 4),
        "region": round(_region_axis(school), 4),
    }


def axes_by_school(schools=None) -> dict:
    """Map every school id to its structural axis values."""
    schools = data.SCHOOLS if schools is None else schools
    return {school["id"]: school_axes(school) for school in schools}
