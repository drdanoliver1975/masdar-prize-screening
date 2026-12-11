"""Zayed Sustainability Prize evaluation criteria used by the prototype.

Source: Prize FAQ (zayedsustainabilityprize.com/en/apply/faq), Health, Food, Energy and Water categories:
Innovation 40%, Impact 30%, Inspiration 30%. The same weights are applied to Climate Action in this
prototype until the Prize confirms the indicator framework for the cycle (HLD DR-12).
"""

CATEGORIES = ["Health", "Food", "Energy", "Water", "Climate Action"]

CRITERIA = [
    {
        "key": "Innovation",
        "weight": 40,
        "summary": "A novel solution, or a transformation of an existing one, that solves a sustainability challenge.",
        "indicators": [
            "Unique value proposition compared with alternatives in the market",
            "Disruptive or transformative rather than incremental",
            "Technically viable (proven in operation, technology readiness level)",
            "Commercially viable (revenue model, unit economics, financial health)",
            "Adopted by the market (paying customers, users, deployments)",
        ],
        "sections": ["I1", "I2", "I3", "I4"],
    },
    {
        "key": "Impact",
        "weight": 30,
        "summary": "Positive change that addresses social, economic, technological or environmental challenges.",
        "indicators": [
            "Has already improved lives, with measured and evidenced results",
            "Environmental or economic outcomes that are quantified and verifiable",
            "Resilience of the organisation and the solution",
            "Good governance (board, audit, safeguarding, reporting)",
            "A detailed, credible plan for using the Prize money",
        ],
        "sections": ["M1", "M2", "M3", "M4"],
    },
    {
        "key": "Inspiration",
        "weight": 30,
        "summary": "Reflects Sheikh Zayed's values of sustainability and human development and inspires others.",
        "indicators": [
            "Reflects the values of sustainability and human development",
            "Can inspire others to act or to replicate the model",
            "Prompts behavioural change in the wider community",
        ],
        "sections": ["N1", "N2", "N3"],
    },
]

CRITERIA_KEYS = [c["key"] for c in CRITERIA]
WEIGHTS = {c["key"]: c["weight"] for c in CRITERIA}

# Score anchors. Masdar told the bid team that today's scoring is too lenient (about half of applicants get
# full marks), so the anchors reserve the top band for independently evidenced, exceptional cases.
SCORE_ANCHORS = [
    ("9-10", "Exceptional. Every indicator is met and the key claims are backed by independent evidence (audited accounts, third-party evaluations, regulator or customer confirmations). Rare: expect well under 10% of applications."),
    ("7-8", "Strong. Most indicators are met with credible evidence; minor gaps or self-reported figures remain."),
    ("5-6", "Adequate. Indicators are addressed but evidence is partial, mostly self-reported or inconsistent in places."),
    ("3-4", "Weak. Several indicators are missing or rest on unsupported claims."),
    ("0-2", "Very weak or not addressed. Claims are vague, contradicted by the evidence, or the solution is not yet operating."),
]

DECISIONS = ["Shortlist for jury", "Request more information", "Do not progress"]


def weighted_total(scores: dict) -> float:
    """Scores are 0-10 per criterion; returns 0-100."""
    total = 0.0
    for k, w in WEIGHTS.items():
        v = scores.get(k)
        if v is None:
            return None
        total += float(v) / 10.0 * w
    return round(total, 1)


def rubric_text() -> str:
    lines = ["ZAYED SUSTAINABILITY PRIZE: EVALUATION CRITERIA (prototype framework)", ""]
    for c in CRITERIA:
        lines.append(f"{c['key']} ({c['weight']}%): {c['summary']}")
        lines.append(f"  Application sections: {', '.join(c['sections'])}")
        for i in c["indicators"]:
            lines.append(f"  - {i}")
        lines.append("")
    lines.append("SCORE ANCHORS (0-10 per criterion)")
    for band, text in SCORE_ANCHORS:
        lines.append(f"  {band}: {text}")
    lines.append("")
    lines.append("ELIGIBILITY (from the Prize FAQ)")
    lines.append("  - Small and medium-sized enterprises (SME, as defined in the applicant's country) or non-profit organisations (NPO).")
    lines.append("  - One category per entity; previous winners cannot enter again.")
    lines.append("  - Early-stage start-ups, demonstration projects and prototypes are not awarded, unless the start-up shows a proven track record of innovation, impact and inspiration.")
    lines.append("  - Application in English; up to five attachments (Word, PDF or JPG, 4 MB each); one YouTube or Vimeo video link.")
    return "\n".join(lines)
