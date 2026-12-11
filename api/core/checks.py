"""Rule-based eligibility and due-diligence evidence checks.

These run before the AI analysis, are repeatable and need no model. Their results are passed to Claude
as context and shown to the reviewer alongside the AI findings.
"""
import re
from datetime import date

from .config import settings
from .criteria import CATEGORIES

ALLOWED_EXT = {".pdf", ".doc", ".docx", ".jpg", ".jpeg"}
MAX_ATTACHMENTS = 5
MAX_ATTACHMENT_BYTES = 4 * 1024 * 1024

# Simulated sanctions / adverse-media list for the prototype. A real deployment calls an approved screening
# provider through the integration layer (HLD I-05).
SIMULATED_WATCHLIST = {"northwind reclamation llc", "azure crest trading fze", "k. o. marlow"}


def _chk(cid, group, name, status, detail, ref=""):
    return {"id": cid, "group": group, "name": name, "status": status, "detail": detail, "ref": ref}


def _pct_diff(a, b):
    if not a or not b:
        return None
    return abs(a - b) / max(abs(a), abs(b))


def run_checks(app: dict, attachments: list, other_apps: list) -> dict:
    """app: application form dict. attachments: [{id, filename, size}] as stored.
    other_apps: [{id, registration_number}] of other submissions this cycle (duplicate check)."""
    org = app.get("organisation", {})
    sol = app.get("solution", {})
    out = []

    # ---------- eligibility ----------
    otype = org.get("type")
    out.append(_chk("E1", "Eligibility", "Organisation is an SME or NPO",
                    "Pass" if otype in ("SME", "NPO") else "Fail",
                    f"Declared type: {otype or 'not stated'}.", "Organisation"))
    emp = org.get("employees")
    if otype == "SME":
        if emp is None:
            out.append(_chk("E2", "Eligibility", "SME size", "Warn", "Employee count not stated.", "Organisation"))
        elif emp > settings.sme_max_employees:
            out.append(_chk("E2", "Eligibility", "SME size", "Fail",
                            f"{emp} employees is above the indicative SME ceiling of {settings.sme_max_employees}. Confirm against the national SME definition for {org.get('country')}.",
                            "Organisation"))
        else:
            out.append(_chk("E2", "Eligibility", "SME size", "Pass", f"{emp} employees, within the indicative SME ceiling of {settings.sme_max_employees}.", "Organisation"))
    else:
        out.append(_chk("E2", "Eligibility", "SME size", "Pass", "Not applicable to a non-profit.", "Organisation"))
    cat = app.get("category")
    out.append(_chk("E3", "Eligibility", "Valid Prize category", "Pass" if cat in CATEGORIES else "Fail", f"Category: {cat or 'not stated'}.", "Category"))
    out.append(_chk("E4", "Eligibility", "Not a previous winner",
                    "Fail" if org.get("previous_winner") else "Pass",
                    "Declared as a previous Prize winner, which is not allowed." if org.get("previous_winner") else "Declared not a previous winner.", "Organisation"))
    stage = sol.get("stage")
    if stage == "Prototype":
        out.append(_chk("E5", "Eligibility", "Solution is operating, not a prototype", "Fail", "The solution is declared as a prototype. Prototypes and demonstration projects are not awarded.", "Solution"))
    elif stage == "Pilot":
        out.append(_chk("E5", "Eligibility", "Solution is operating, not a prototype", "Warn", "The solution is at pilot stage. The applicant must show a proven track record.", "Solution"))
    else:
        out.append(_chk("E5", "Eligibility", "Solution is operating, not a prototype", "Pass", f"Stage: {stage or 'not stated'}; TRL {sol.get('trl', '?')}.", "Solution"))
    decl = app.get("declarations", {})
    out.append(_chk("E6", "Eligibility", "English and declarations",
                    "Pass" if decl.get("english") and decl.get("accurate") else "Fail",
                    "Written in English, information declared accurate." if decl.get("english") and decl.get("accurate") else "A required declaration is missing.", "Declarations"))
    bad = []
    if len(attachments) > MAX_ATTACHMENTS:
        bad.append(f"{len(attachments)} attachments (maximum {MAX_ATTACHMENTS})")
    for a in attachments:
        ext = "." + a["filename"].rsplit(".", 1)[-1].lower() if "." in a["filename"] else ""
        if ext not in ALLOWED_EXT:
            bad.append(f"{a['filename']}: file type not allowed")
        if a.get("size", 0) > MAX_ATTACHMENT_BYTES:
            bad.append(f"{a['filename']}: larger than 4 MB")
    out.append(_chk("E7", "Eligibility", "Attachments within the rules", "Warn" if bad else "Pass",
                    "; ".join(bad) if bad else f"{len(attachments)} attachment(s), all Word, PDF or JPG and under 4 MB.", "Attachments"))
    vid = app.get("video_url", "") or ""
    if not vid:
        out.append(_chk("E8", "Eligibility", "Video link", "Warn", "No video link given (optional but expected).", "Video"))
    elif re.match(r"^https://(www\.)?(youtube\.com|youtu\.be|vimeo\.com)/", vid):
        out.append(_chk("E8", "Eligibility", "Video link", "Pass", "YouTube or Vimeo link.", "Video"))
    else:
        out.append(_chk("E8", "Eligibility", "Video link", "Warn", "Video link is not on YouTube or Vimeo.", "Video"))
    reg = (org.get("registration_number") or "").strip().lower()
    dup = [o["id"] for o in other_apps if reg and (o.get("registration_number") or "").strip().lower() == reg]
    out.append(_chk("E9", "Eligibility", "One application per entity", "Fail" if dup else "Pass",
                    f"Same registration number as {', '.join(dup)}." if dup else "No other application from this entity this cycle.", "Organisation"))

    # ---------- due diligence ----------
    out.append(_chk("D1", "Due diligence", "Registration number provided",
                    "Pass" if reg else "Fail", f"Registration: {org.get('registration_number') or 'missing'}.", "Organisation"))
    fins = sorted(app.get("financials", []), key=lambda f: f.get("year", 0))
    this_year = int(settings.prize_cycle) - 1 if str(settings.prize_cycle).isdigit() else date.today().year
    years = [f["year"] for f in fins]
    audited = [f for f in fins if f.get("audited")]
    if len(fins) >= 3 and len(audited) >= 2:
        out.append(_chk("D2", "Due diligence", "Three years of financial statements", "Pass", f"Years {', '.join(map(str, years))}; {len(audited)} audited.", "Financials"))
    elif fins:
        out.append(_chk("D2", "Due diligence", "Three years of financial statements", "Warn", f"Years {', '.join(map(str, years))}; {len(audited)} audited. Three years with at least two audited is expected.", "Financials"))
    else:
        out.append(_chk("D2", "Due diligence", "Three years of financial statements", "Fail", "No financial statements provided.", "Financials"))
    stated = org.get("stated_annual_revenue_usd")
    latest = fins[-1] if fins else None
    if stated and latest:
        d = _pct_diff(stated, latest.get("revenue_usd"))
        st = "Pass" if d is not None and d <= 0.10 else ("Warn" if d is not None and d <= 0.25 else "Fail")
        out.append(_chk("D3", "Due diligence", "Stated revenue matches the accounts", st,
                        f"Profile states USD {stated:,.0f}; {latest['year']} accounts show USD {latest.get('revenue_usd', 0):,.0f} ({(d or 0) * 100:.0f}% difference).", "Organisation, Financials"))
    else:
        out.append(_chk("D3", "Due diligence", "Stated revenue matches the accounts", "Warn", "Revenue not stated in the profile or no accounts to compare.", "Financials"))
    head = (app.get("headline") or {}).get("beneficiaries_total")
    metric_ben = [m for m in app.get("impact_metrics", []) if m.get("kind") == "beneficiaries"]
    if head and metric_ben:
        total = sum(m.get("value", 0) for m in metric_ben)
        d = _pct_diff(head, total)
        st = "Pass" if d <= 0.10 else ("Warn" if d <= 0.30 else "Fail")
        out.append(_chk("D4", "Due diligence", "Beneficiary numbers are consistent", st,
                        f"Headline {head:,} people; impact table sums to {total:,} ({d * 100:.0f}% difference).", "Headline, Impact metrics"))
    else:
        out.append(_chk("D4", "Due diligence", "Beneficiary numbers are consistent", "Warn", "No beneficiary figures to reconcile.", "Impact metrics"))
    fy, yo = org.get("founded_year"), org.get("years_operating")
    if fy and yo is not None:
        expect = this_year + 1 - fy
        st = "Pass" if abs(expect - yo) <= 1 else "Fail"
        out.append(_chk("D5", "Due diligence", "Founding year matches years of operation", st,
                        f"Founded {fy}, so about {expect} years by {this_year + 1}; application says {yo}.", "Organisation"))
    plan = app.get("prize_plan", [])
    if plan:
        total = sum(p.get("amount_usd", 0) for p in plan)
        st = "Pass" if total == settings.prize_amount_usd else "Fail"
        out.append(_chk("D6", "Due diligence", "Prize money plan adds up", st,
                        f"Plan totals USD {total:,.0f} against the USD {settings.prize_amount_usd:,.0f} award.", "M4"))
    else:
        out.append(_chk("D6", "Due diligence", "Prize money plan adds up", "Fail", "No itemised Prize money plan.", "M4"))
    att_ids = {a["id"] for a in attachments}
    metrics = app.get("impact_metrics", [])
    unlinked = [m["id"] for m in metrics if not m.get("evidence") or m["evidence"] not in att_ids]
    if not metrics:
        out.append(_chk("D7", "Due diligence", "Impact metrics cite evidence", "Fail", "No impact metrics.", "Impact metrics"))
    else:
        st = "Pass" if not unlinked else ("Warn" if len(unlinked) <= len(metrics) / 2 else "Fail")
        out.append(_chk("D7", "Due diligence", "Impact metrics cite evidence", st,
                        f"{len(metrics) - len(unlinked)} of {len(metrics)} metrics link to an attachment." + (f" No evidence for {', '.join(unlinked)}." if unlinked else ""), "Impact metrics"))
    if len(fins) >= 2:
        losses = [f for f in fins if f.get("net_income_usd", 0) < 0]
        growth = _growth(fins)
        if len(losses) == len(fins):
            st, dt = "Warn", f"Loss-making in every year provided; revenue growth {growth}."
        else:
            st, dt = "Pass", f"Profitable or break-even in {len(fins) - len(losses)} of {len(fins)} years; revenue growth {growth}."
        if otype == "NPO":
            dt += " (Non-profit: surplus is not expected; check reserves and funding mix.)"
            st = "Pass" if st == "Warn" else st
        out.append(_chk("D8", "Due diligence", "Financial health", st, dt, "Financials"))
    names = [org.get("name", "")] + [p for p in (org.get("principals") or [])]
    hits = [n for n in names if n and n.strip().lower() in SIMULATED_WATCHLIST]
    out.append(_chk("D9", "Due diligence", "Sanctions and adverse media (simulated)", "Fail" if hits else "Pass",
                    f"Possible match: {', '.join(hits)}. Manual review required." if hits else "No match on the prototype's simulated list. Production uses an approved screening provider.", "Organisation"))

    counts = {s: sum(1 for c in out if c["status"] == s) for s in ("Pass", "Warn", "Fail")}
    elig_fail = any(c["status"] == "Fail" for c in out if c["group"] == "Eligibility")
    elig_warn = any(c["status"] == "Warn" for c in out if c["group"] == "Eligibility" and c["id"] in ("E2", "E5"))
    eligibility = "Ineligible" if elig_fail else ("Check" if elig_warn else "Eligible")
    return {"checks": out, "counts": counts, "eligibility": eligibility}


def _growth(fins):
    a, b = fins[0].get("revenue_usd") or 0, fins[-1].get("revenue_usd") or 0
    if not a:
        return "not measurable"
    n = len(fins) - 1
    cagr = (b / a) ** (1 / n) - 1 if a > 0 and b > 0 else None
    return f"{cagr * 100:.0f}% a year" if cagr is not None else "not measurable"
