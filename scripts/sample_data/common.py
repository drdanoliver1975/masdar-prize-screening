"""Shared structure for the synthetic application forms.

All organisations, people, figures and documents in the samples are fictional and exist only to exercise
the prototype. Any resemblance to a real organisation is unintended.
"""

QUESTIONS = [
    ("I1", "Innovation", "Describe the problem and your solution. What is new about it?"),
    ("I2", "Innovation", "What is your unique value proposition compared with alternatives?"),
    ("I3", "Innovation", "How have you proven technical and commercial viability?"),
    ("I4", "Innovation", "How has the market adopted your solution?"),
    ("M1", "Impact", "How has your solution already improved lives? Give measured results."),
    ("M2", "Impact", "What environmental and economic impact has it delivered?"),
    ("M3", "Impact", "How is your organisation resilient and well governed?"),
    ("M4", "Impact", "How will you use the Prize money?"),
    ("N1", "Inspiration", "How does your work reflect Sheikh Zayed's values of sustainability and human development?"),
    ("N2", "Inspiration", "How does your work inspire others or get replicated elsewhere?"),
    ("N3", "Inspiration", "How does your solution change behaviour in the wider community?"),
]


def build(sample_id, quality, organisation, category, solution, headline, answers, impact_metrics, financials,
          prize_plan, attachments, video_url, declarations=None):
    assert len(answers) == len(QUESTIONS), sample_id
    return {
        "sample_id": sample_id,
        "sample_quality": quality,
        "organisation": organisation,
        "category": category,
        "solution": solution,
        "headline": headline,
        "answers": [{"id": q[0], "section": q[1], "question": q[2], "answer": a.strip()} for q, a in zip(QUESTIONS, answers)],
        "impact_metrics": impact_metrics,
        "financials": financials,
        "prize_plan": prize_plan,
        "attachments": attachments,
        "video_url": video_url,
        "declarations": declarations or {"english": True, "accurate": True, "consent_to_checks": True},
    }


def m(id, metric, value, unit, period, evidence, kind="outcome"):
    return {"id": id, "metric": metric, "value": value, "unit": unit, "period": period, "evidence": evidence, "kind": kind}


def f(year, revenue, net, assets, audited=True):
    return {"year": year, "revenue_usd": revenue, "net_income_usd": net, "total_assets_usd": assets, "audited": audited}


def att(id, filename, title, text):
    return {"id": id, "filename": filename, "title": title, "text": text.strip()}
