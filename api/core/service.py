"""Business logic behind the HTTP API and the queue worker. Host-agnostic: function_app.py and the local dev
server both call dispatch(), and the queue trigger calls process_analysis()."""
import base64
import json
import os
import re
import secrets
import threading
import traceback
from datetime import datetime, timezone

from . import ai, apikey, checks as rules
from .auth import ALL_ROLES, DEMO_USERS, ROLE_ADMIN, ROLE_INTAKE, ROLE_LABELS, ROLE_REVIEWER, AuthError, User, authenticate
from .config import settings
from .criteria import CRITERIA, CRITERIA_KEYS, DECISIONS, weighted_total
from .pdfgen import text_to_pdf
from .store import get_store

SAMPLES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "samples")
PK = f"cycle{settings.prize_cycle}"
STAGES = ["Submitted", "Screening", "Analysing", "In review", "Decided"]


class ApiError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def audit(app_id, user_name, action, detail=""):
    ts = datetime.now(timezone.utc)
    rk = f"{9999999999999 - int(ts.timestamp() * 1000):013d}-{secrets.token_hex(3)}"
    get_store().upsert("Audit", {"PartitionKey": app_id, "RowKey": rk, "at": ts.isoformat(timespec="seconds"), "who": user_name, "action": action, "detail": detail[:2000]})


# ------------------------------------------------------------------ samples
def _load_samples():
    out = []
    for fn in sorted(os.listdir(SAMPLES_DIR)):
        if fn.endswith(".json"):
            with open(os.path.join(SAMPLES_DIR, fn), encoding="utf-8") as f:
                out.append(json.load(f))
    return out


_SAMPLES = None


def samples():
    global _SAMPLES
    if _SAMPLES is None:
        _SAMPLES = _load_samples()
    return _SAMPLES


def sample_summary(s):
    return {"id": s["sample_id"], "quality": s["sample_quality"], "orgName": s["organisation"]["name"], "orgType": s["organisation"]["type"],
            "country": s["organisation"]["country"], "category": s["category"], "solution": s["solution"]["name"], "tagline": s["solution"]["tagline"],
            "attachments": len(s.get("attachments", []))}


# ------------------------------------------------------------------ access rules
def _can_see(user: User, ent: dict) -> bool:
    if user.has(ROLE_INTAKE):
        return True
    return ent.get("assignedTo") == user.oid


def _can_review(user: User, ent: dict) -> bool:
    return user.is_admin or (ROLE_REVIEWER in user.roles and ent.get("assignedTo") == user.oid)


def _get_app(user, app_id):
    ent = get_store().get("Applications", PK, app_id)
    if not ent or not _can_see(user, ent):
        raise ApiError(404, "Application not found")
    return ent


# ------------------------------------------------------------------ users
def touch_user(user: User):
    st = get_store()
    prev = st.get("Users", "users", user.oid) or {}
    ent = {"PartitionKey": "users", "RowKey": user.oid, "name": user.name, "email": user.email, "roles": user.roles,
           "jobTitle": user.jobTitle or prev.get("jobTitle", ""), "theme": prev.get("theme", "system"), "lastSeen": now(),
           "firstSeen": prev.get("firstSeen", now())}
    st.upsert("Users", ent)
    return ent


def known_users():
    rows = {u["RowKey"]: u for u in get_store().query("Users", "users")}
    if settings.auth_mode == "demo":
        for d in DEMO_USERS:
            rows.setdefault(d["oid"], {"RowKey": d["oid"], "name": d["name"], "email": d["email"], "roles": d["roles"], "jobTitle": d["jobTitle"], "theme": "system"})
    return [{"oid": k, "name": v.get("name"), "email": v.get("email"), "roles": v.get("roles", []), "roleLabels": [ROLE_LABELS.get(r, r) for r in v.get("roles", [])],
             "jobTitle": v.get("jobTitle", ""), "lastSeen": v.get("lastSeen")} for k, v in rows.items()]


# ------------------------------------------------------------------ handlers
def h_config(user, body, params):
    return {"authMode": settings.auth_mode, "tenantId": settings.tenant_id, "clientId": settings.client_id, "apiScope": settings.api_scope,
            "aiMode": settings.effective_ai_mode(), "model": settings.ai_model, "effort": settings.ai_effort, "tokenBudget": settings.ai_token_budget,
            "maxOutputTokens": settings.ai_max_output_tokens, "cycle": settings.prize_cycle, "prizeAmountUsd": settings.prize_amount_usd,
            "criteria": CRITERIA, "decisions": DECISIONS, "stages": STAGES,
            "demoUsers": [{**d, "roleLabels": [ROLE_LABELS[r] for r in d["roles"]]} for d in DEMO_USERS] if settings.auth_mode == "demo" else []}


def h_me(user, body, params):
    ent = touch_user(user)
    return {**user.public(), "jobTitle": ent.get("jobTitle", ""), "theme": ent.get("theme", "system"), "firstSeen": ent.get("firstSeen")}


def h_prefs(user, body, params):
    st = get_store()
    ent = st.get("Users", "users", user.oid) or touch_user(user)
    theme = body.get("theme")
    if theme is not None:
        if theme not in ("system", "light", "dark"):
            raise ApiError(400, "theme must be system, light or dark")
        ent["theme"] = theme
    if "jobTitle" in body:
        ent["jobTitle"] = str(body["jobTitle"])[:120]
    st.upsert("Users", ent)
    return {"theme": ent["theme"], "jobTitle": ent.get("jobTitle", "")}


def h_users(user, body, params):
    if not user.has(ROLE_INTAKE):
        raise ApiError(403, "Admins and intake officers only")
    return {"users": known_users(), "roles": [{"value": r, "label": ROLE_LABELS[r]} for r in ALL_ROLES]}


def h_samples(user, body, params):
    return {"samples": [sample_summary(s) for s in samples()]}


def h_sample(user, body, params):
    s = next((x for x in samples() if x["sample_id"] == params["id"]), None)
    if not s:
        raise ApiError(404, "Sample not found")
    return s


def h_list(user, body, params):
    rows = get_store().query("Applications", PK)
    rows = [r for r in rows if _can_see(user, r)]
    rows.sort(key=lambda r: r.get("submittedAt", ""), reverse=True)
    return {"applications": [_app_public(r) for r in rows]}


def _app_public(r):
    keys = ["orgName", "orgType", "country", "category", "solution", "sampleId", "sampleQuality", "stage", "eligibility", "aiSuggestedTotal",
            "aiRecommendation", "finalTotal", "decision", "decisionBy", "decisionAt", "assignedTo", "assignedToName", "submittedAt", "submittedByName",
            "tokensUsed", "costUsd", "engine", "lastRunId", "error", "checkCounts"]
    out = {"id": r["RowKey"]}
    out.update({k: r.get(k) for k in keys})
    return out


def h_create(user, body, params):
    if not user.has(ROLE_INTAKE):
        raise ApiError(403, "Only intake officers can submit applications")
    s = next((x for x in samples() if x["sample_id"] == body.get("sampleId")), None)
    if not s:
        raise ApiError(400, "Choose one of the sample applications")
    st = get_store()
    app_id = f"ZSP{settings.prize_cycle[-2:]}-{secrets.token_hex(2).upper()}"
    form = json.loads(json.dumps(s))
    form["id"] = app_id
    atts_meta = []
    for a in form.pop("attachments", []):
        fn = a["filename"]
        data = text_to_pdf(a["title"], a["text"])
        st.put_blob(f"{app_id}/attachments/{a['id']}-{fn}", data, "application/pdf")
        st.put_blob(f"{app_id}/attachments/{a['id']}-{fn}.txt", a["text"].encode("utf-8"), "text/plain")  # extracted text for analysis
        atts_meta.append({"id": a["id"], "filename": fn, "title": a["title"], "size": len(data), "contentType": "application/pdf"})
    form["attachments"] = atts_meta
    st.put_blob(f"{app_id}/application.json", json.dumps(form, indent=1).encode("utf-8"), "application/json")
    assignee = body.get("assignedTo") or ""
    assignee_name = next((u["name"] for u in known_users() if u["oid"] == assignee), "") if assignee else ""
    ent = {"PartitionKey": PK, "RowKey": app_id, "orgName": form["organisation"]["name"], "orgType": form["organisation"]["type"],
           "country": form["organisation"]["country"], "category": form["category"], "solution": form["solution"]["name"],
           "registration": form["organisation"].get("registration_number", ""), "sampleId": s["sample_id"], "sampleQuality": s["sample_quality"],
           "stage": "Submitted", "submittedAt": now(), "submittedBy": user.oid, "submittedByName": user.name,
           "assignedTo": assignee, "assignedToName": assignee_name}
    st.upsert("Applications", ent)
    audit(app_id, user.name, "Submitted", f"Sample {s['sample_id']} submitted for {ent['orgName']}" + (f"; assigned to {assignee_name}" if assignee_name else ""))
    if body.get("analyse", True):
        _start_analysis(app_id, user)
    return _app_public(st.get("Applications", PK, app_id))


ALLOWED_UPLOAD = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx", "application/msword": ".doc"}


def h_upload(user, body, params):
    if not user.has(ROLE_INTAKE):
        raise ApiError(403, "Only intake officers can add attachments")
    app_id = params["id"]
    ent = _get_app(user, app_id)
    st = get_store()
    form = json.loads(st.get_blob(f"{app_id}/application.json"))
    if len(form["attachments"]) >= rules.MAX_ATTACHMENTS:
        raise ApiError(400, "The Prize allows up to five attachments")
    ctype = body.get("contentType", "")
    if ctype not in ALLOWED_UPLOAD:
        raise ApiError(400, "Attachments must be PDF, Word or JPG")
    data = base64.b64decode(body.get("data", ""))
    if len(data) > rules.MAX_ATTACHMENT_BYTES:
        raise ApiError(400, "Attachments must be 4 MB or smaller")
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", body.get("filename", "file"))[:80]
    aid = f"A{len(form['attachments']) + 1}"
    st.put_blob(f"{app_id}/attachments/{aid}-{name}", data, ctype)
    form["attachments"].append({"id": aid, "filename": name, "title": body.get("title") or name, "size": len(data), "contentType": ctype, "uploadedBy": user.name})
    st.put_blob(f"{app_id}/application.json", json.dumps(form, indent=1).encode("utf-8"), "application/json")
    audit(app_id, user.name, "Attachment added", f"{aid} {name} ({len(data) // 1024} KB)")
    return {"attachments": form["attachments"]}


def h_get(user, body, params):
    app_id = params["id"]
    ent = _get_app(user, app_id)
    st = get_store()
    form = json.loads(st.get_blob(f"{app_id}/application.json") or b"{}")
    run = None
    if ent.get("lastRunId"):
        raw = st.get_blob(f"{app_id}/runs/{ent['lastRunId']}/run.json")
        run = json.loads(raw) if raw else None
    review = st.get("Reviews", app_id, "current") or {}
    log = sorted(st.query("Audit", app_id), key=lambda a: a["RowKey"])
    return {"application": _app_public(ent), "form": form, "run": run,
            "review": {k: review.get(k) for k in ("findings", "scores", "notes", "updatedAt", "updatedBy")},
            "audit": [{"at": a["at"], "who": a["who"], "action": a["action"], "detail": a.get("detail", "")} for a in log],
            "canReview": _can_review(user, ent), "canManage": user.has(ROLE_INTAKE)}


def h_file(user, body, params):
    app_id = params["id"]
    _get_app(user, app_id)
    path = params["path"]
    if ".." in path or not path.startswith("attachments/"):
        raise ApiError(400, "Bad path")
    data = get_store().get_blob(f"{app_id}/{path}")
    if data is None:
        raise ApiError(404, "File not found")
    ctype = "application/pdf" if path.endswith(".pdf") else ("image/jpeg" if path.endswith(".jpg") else "application/octet-stream")
    return ("__raw__", data, ctype)


def h_assign(user, body, params):
    if not user.has(ROLE_INTAKE):
        raise ApiError(403, "Only intake officers can assign reviewers")
    app_id = params["id"]
    ent = _get_app(user, app_id)
    oid = body.get("assignedTo", "")
    u = next((x for x in known_users() if x["oid"] == oid), None)
    if not u or ROLE_REVIEWER not in u["roles"] and ROLE_ADMIN not in u["roles"]:
        raise ApiError(400, "Choose a reviewer")
    ent.update({"assignedTo": oid, "assignedToName": u["name"]})
    get_store().upsert("Applications", ent)
    audit(app_id, user.name, "Assigned", f"Assigned to {u['name']}")
    return _app_public(ent)


def h_analyse(user, body, params):
    app_id = params["id"]
    ent = _get_app(user, app_id)
    if not (user.has(ROLE_INTAKE) or _can_review(user, ent)):
        raise ApiError(403, "Not allowed")
    if ent.get("stage") in ("Screening", "Analysing"):
        raise ApiError(409, "Analysis is already running")
    if ent.get("stage") == "Decided":
        raise ApiError(409, "A decision has been recorded; analysis is locked")
    _start_analysis(app_id, user)
    return _app_public(get_store().get("Applications", PK, app_id))


def _start_analysis(app_id, user):
    st = get_store()
    ent = st.get("Applications", PK, app_id)
    ent.update({"stage": "Screening", "error": ""})
    st.upsert("Applications", ent)
    audit(app_id, user.name, "Analysis requested", f"Engine: {settings.effective_ai_mode()} ({settings.ai_model})")
    msg = {"appId": app_id, "requestedBy": user.name}
    if settings.process_inline:
        threading.Thread(target=process_analysis, args=(msg,), daemon=True).start()
    else:
        st.enqueue(msg)


def process_analysis(msg: dict):
    """Queue worker: rule checks, then the AI analysis, then open the review."""
    st = get_store()
    app_id = msg["appId"]
    who = msg.get("requestedBy", "system")
    ent = st.get("Applications", PK, app_id)
    if not ent:
        return
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S") + "-" + secrets.token_hex(2)
    try:
        form = json.loads(st.get_blob(f"{app_id}/application.json"))
        others = [{"id": r["RowKey"], "registration_number": r.get("registration")} for r in st.query("Applications", PK) if r["RowKey"] != app_id]
        chk = rules.run_checks(form, form.get("attachments", []), others)
        ent.update({"stage": "Analysing", "eligibility": chk["eligibility"], "checkCounts": chk["counts"]})
        st.upsert("Applications", ent)
        audit(app_id, "System", "Rule checks complete", f"{chk['eligibility']}: {chk['counts']['Pass']} pass, {chk['counts']['Warn']} flagged, {chk['counts']['Fail']} failed")

        atts = []
        for a in form.get("attachments", []):
            base = f"{app_id}/attachments/{a['id']}-{a['filename']}"
            txt = st.get_blob(base + ".txt")
            item = {"id": a["id"], "filename": a["filename"], "title": a.get("title")}
            if txt:
                item["text"] = txt.decode("utf-8")
            elif a.get("contentType") == "application/pdf":
                item["pdf_b64"] = base64.b64encode(st.get_blob(base)).decode()
            elif a.get("contentType") == "image/jpeg":
                item["image_b64"] = base64.b64encode(st.get_blob(base)).decode()
                item["media_type"] = "image/jpeg"
            else:
                continue  # Word files need conversion first (production: document intelligence step)
            atts.append(item)
        out = ai.analyse(form, chk, atts)
        res, meta = out["result"], out["meta"]
        sugg = {c["criterion"]: c["suggested_score"] for c in res["criteria"]}
        run = {"runId": run_id, "at": now(), "requestedBy": who, "checks": chk, "analysis": res, "meta": meta,
               "suggestedScores": sugg, "suggestedTotal": weighted_total(sugg)}
        st.put_blob(f"{app_id}/runs/{run_id}/run.json", json.dumps(run, indent=1).encode("utf-8"), "application/json")
        st.upsert("Runs", {"PartitionKey": app_id, "RowKey": run_id, "at": run["at"], "engine": meta["engine"], "model": meta["model"],
                           "tokens": meta["usage"]["total_tokens"], "inputTokens": meta["usage"]["input_tokens"], "outputTokens": meta["usage"]["output_tokens"],
                           "costUsd": meta["cost_usd"], "elapsed": meta["elapsed_s"]})
        prev_tokens = ent.get("tokensUsed") or 0
        ent = st.get("Applications", PK, app_id)
        ent.update({"stage": "In review", "lastRunId": run_id, "aiSuggestedTotal": run["suggestedTotal"], "aiRecommendation": res.get("recommendation"),
                    "tokensUsed": prev_tokens + meta["usage"]["total_tokens"], "costUsd": round((ent.get("costUsd") or 0) + meta["cost_usd"], 4),
                    "engine": meta["engine"], "error": ""})
        st.upsert("Applications", ent)
        # A new run resets the reviewer's finding actions (finding ids belong to a run) but keeps notes.
        rv = st.get("Reviews", app_id, "current") or {"PartitionKey": app_id, "RowKey": "current"}
        rv.update({"runId": run_id, "findings": {}, "scores": rv.get("scores") or {}, "notes": rv.get("notes", "")})
        st.upsert("Reviews", rv)
        audit(app_id, "System", "AI analysis complete",
              f"{meta['engine']} {meta['model']}: suggested {run['suggestedTotal']}/100, {res.get('recommendation')}; "
              f"{meta['usage']['total_tokens']:,} tokens, USD {meta['cost_usd']:.2f}")
    except Exception as e:  # surface the failure to the user; the run can be retried
        traceback.print_exc()
        ent = st.get("Applications", PK, app_id) or ent
        ent.update({"stage": "Submitted", "error": f"Analysis failed: {e}"[:500]})
        st.upsert("Applications", ent)
        audit(app_id, "System", "Analysis failed", str(e)[:1000])


def _finding_ids(run):
    ids = []
    for c in (run or {}).get("analysis", {}).get("criteria", []):
        ids += [f["id"] for f in c.get("findings", [])]
    return ids


def h_review(user, body, params):
    app_id = params["id"]
    ent = _get_app(user, app_id)
    if not _can_review(user, ent):
        raise ApiError(403, "Only the assigned reviewer can review this application")
    if ent.get("stage") != "In review":
        raise ApiError(409, "This application is not open for review")
    st = get_store()
    rv = st.get("Reviews", app_id, "current") or {"PartitionKey": app_id, "RowKey": "current", "findings": {}, "scores": {}}
    run = json.loads(st.get_blob(f"{app_id}/runs/{ent['lastRunId']}/run.json"))
    valid = set(_finding_ids(run))
    changed = []
    for fid, v in (body.get("findings") or {}).items():
        if fid not in valid:
            raise ApiError(400, f"Unknown finding {fid}")
        state = v.get("state")
        if state not in ("accepted", "amended", "rejected", "open"):
            raise ApiError(400, "state must be accepted, amended, rejected or open")
        if state in ("amended", "rejected") and not (v.get("rationale") or "").strip():
            raise ApiError(400, f"{fid}: give a reason when you amend or reject a finding")
        if state == "amended" and not (v.get("text") or "").strip():
            raise ApiError(400, f"{fid}: write the amended finding")
        rv["findings"][fid] = {"state": state, "text": (v.get("text") or "")[:3000], "rationale": (v.get("rationale") or "")[:2000], "by": user.name, "at": now()}
        changed.append(f"{fid} {state}")
    for k, v in (body.get("scores") or {}).items():
        if k not in CRITERIA_KEYS:
            raise ApiError(400, f"Unknown criterion {k}")
        if v is None or v == "":
            rv["scores"].pop(k, None)
            continue
        v = float(v)
        if not 0 <= v <= 10:
            raise ApiError(400, "Scores are 0 to 10")
        rv["scores"][k] = v
        changed.append(f"{k} score {v:g}")
    if "notes" in body:
        rv["notes"] = str(body["notes"])[:5000]
    rv.update({"updatedAt": now(), "updatedBy": user.name})
    st.upsert("Reviews", rv)
    if changed:
        audit(app_id, user.name, "Review updated", "; ".join(changed)[:2000])
    return {"findings": rv["findings"], "scores": rv["scores"], "notes": rv.get("notes", ""), "finalTotal": weighted_total(rv["scores"])}


def h_decision(user, body, params):
    app_id = params["id"]
    ent = _get_app(user, app_id)
    if not _can_review(user, ent):
        raise ApiError(403, "Only the assigned reviewer can decide")
    if ent.get("stage") != "In review":
        raise ApiError(409, "This application is not open for a decision")
    st = get_store()
    rv = st.get("Reviews", app_id, "current") or {}
    run = json.loads(st.get_blob(f"{app_id}/runs/{ent['lastRunId']}/run.json"))
    open_ = [f for f in _finding_ids(run) if (rv.get("findings") or {}).get(f, {}).get("state", "open") == "open"]
    if open_:
        raise ApiError(400, f"Act on every AI finding first ({len(open_)} still open)")
    scores = rv.get("scores") or {}
    if any(k not in scores for k in CRITERIA_KEYS):
        raise ApiError(400, "Set your final score for all three criteria")
    decision = body.get("decision")
    if decision not in DECISIONS:
        raise ApiError(400, "Choose a decision")
    rationale = (body.get("rationale") or "").strip()
    if len(rationale) < 20:
        raise ApiError(400, "Explain the decision in a sentence or two")
    questions = [q.strip() for q in body.get("questions") or [] if q.strip()]
    if decision == "Request more information" and not questions:
        raise ApiError(400, "List at least one question for the applicant")
    total = weighted_total(scores)
    rec = {"decision": decision, "rationale": rationale[:4000], "questions": questions[:20], "scores": scores, "total": total,
           "aiSuggestedTotal": ent.get("aiSuggestedTotal"), "aiRecommendation": ent.get("aiRecommendation"), "by": user.name, "at": now(), "runId": ent["lastRunId"]}
    st.put_blob(f"{app_id}/decision.json", json.dumps(rec, indent=1).encode("utf-8"), "application/json")
    ent.update({"stage": "Decided", "decision": decision, "finalTotal": total, "decisionBy": user.name, "decisionAt": rec["at"]})
    st.upsert("Applications", ent)
    differs = " (differs from the AI recommendation)" if decision != ent.get("aiRecommendation") else ""
    audit(app_id, user.name, "Decision recorded", f"{decision}{differs}; final {total}/100 vs AI {ent.get('aiSuggestedTotal')}/100. {rationale[:500]}")
    return _app_public(ent)


def h_reopen(user, body, params):
    if not user.is_admin:
        raise ApiError(403, "Admins only")
    app_id = params["id"]
    ent = _get_app(user, app_id)
    if ent.get("stage") != "Decided":
        raise ApiError(409, "Only decided applications can be reopened")
    ent.update({"stage": "In review", "decision": "", "decisionBy": "", "decisionAt": ""})
    get_store().upsert("Applications", ent)
    audit(app_id, user.name, "Reopened", (body.get("reason") or "")[:500])
    return _app_public(ent)


def h_usage(user, body, params):
    if not user.has(ROLE_INTAKE):
        raise ApiError(403, "Admins and intake officers only")
    st = get_store()
    rows = []
    for a in st.query("Applications", PK):
        for r in st.query("Runs", a["RowKey"]):
            rows.append({"appId": a["RowKey"], "orgName": a.get("orgName"), **{k: r.get(k) for k in ("at", "engine", "model", "tokens", "inputTokens", "outputTokens", "costUsd", "elapsed")}})
    rows.sort(key=lambda r: r["at"], reverse=True)
    real = [r for r in rows if r["engine"] == "anthropic"]
    return {"runs": rows, "budget": settings.ai_token_budget,
            "totals": {"runs": len(rows), "tokens": sum(r["tokens"] or 0 for r in rows), "costUsd": round(sum(r["costUsd"] or 0 for r in rows), 2),
                       "avgTokens": round(sum(r["tokens"] for r in real) / len(real)) if real else None,
                       "overBudget": sum(1 for r in real if (r["tokens"] or 0) > settings.ai_token_budget)}}


def _admin(user):
    if not user.is_admin:
        raise ApiError(403, "Only admins can manage the API key")


def h_key_status(user, body, params):
    _admin(user)
    return apikey.status()


def h_key_set(user, body, params):
    _admin(user)
    try:
        st = apikey.set_key(body.get("key", ""), user.name)
    except apikey.KeyError_ as e:
        raise ApiError(400, str(e))
    audit("SYSTEM", user.name, "API key set", f"Anthropic key ending {st.get('last4', '')} saved to Key Vault")
    return st


def h_key_remove(user, body, params):
    _admin(user)
    try:
        st = apikey.remove_key(user.name)
    except apikey.KeyError_ as e:
        raise ApiError(400, str(e))
    audit("SYSTEM", user.name, "API key removed", "Anthropic key deleted from Key Vault (soft delete)")
    return st


# ------------------------------------------------------------------ routing
ROUTES = [
    ("GET", r"config", h_config, False),
    ("GET", r"me", h_me, True),
    ("PUT", r"me/preferences", h_prefs, True),
    ("GET", r"users", h_users, True),
    ("GET", r"samples", h_samples, True),
    ("GET", r"samples/(?P<id>[A-Za-z0-9-]+)", h_sample, True),
    ("GET", r"applications", h_list, True),
    ("POST", r"applications", h_create, True),
    ("GET", r"applications/(?P<id>[A-Za-z0-9-]+)", h_get, True),
    ("POST", r"applications/(?P<id>[A-Za-z0-9-]+)/attachments", h_upload, True),
    ("GET", r"applications/(?P<id>[A-Za-z0-9-]+)/files/(?P<path>.+)", h_file, True),
    ("POST", r"applications/(?P<id>[A-Za-z0-9-]+)/assign", h_assign, True),
    ("POST", r"applications/(?P<id>[A-Za-z0-9-]+)/analyse", h_analyse, True),
    ("PUT", r"applications/(?P<id>[A-Za-z0-9-]+)/review", h_review, True),
    ("POST", r"applications/(?P<id>[A-Za-z0-9-]+)/decision", h_decision, True),
    ("POST", r"applications/(?P<id>[A-Za-z0-9-]+)/reopen", h_reopen, True),
    ("GET", r"usage", h_usage, True),
    ("GET", r"settings/ai-key", h_key_status, True),
    ("PUT", r"settings/ai-key", h_key_set, True),
    ("POST", r"settings/ai-key/remove", h_key_remove, True),
]


def dispatch(method: str, route: str, headers, body_bytes: bytes):
    """Returns (status, payload, content_type). payload is bytes for files, otherwise JSON-serialisable."""
    route = route.strip("/")
    for m, pattern, fn, needs_auth in ROUTES:
        mt = re.fullmatch(pattern, route)
        if mt and m == method:
            try:
                user = authenticate(headers) if needs_auth else None
                body = json.loads(body_bytes) if body_bytes else {}
                res = fn(user, body, mt.groupdict())
                if isinstance(res, tuple) and res and res[0] == "__raw__":
                    return 200, res[1], res[2]
                return 200, res, "application/json"
            except AuthError as e:
                return e.status, {"error": str(e)}, "application/json"
            except ApiError as e:
                return e.status, {"error": str(e)}, "application/json"
            except json.JSONDecodeError:
                return 400, {"error": "Body must be JSON"}, "application/json"
            except Exception as e:
                traceback.print_exc()
                return 500, {"error": "Server error", "detail": str(e)[:300]}, "application/json"
    return 404, {"error": "Not found"}, "application/json"
