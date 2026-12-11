from conftest import call, drain


def submit(store, sample="SYN-01", reviewer="demo-rev-1"):
    st, app = call("POST", "applications", body={"sampleId": sample, "assignedTo": reviewer})
    assert st == 200, app
    drain(store)
    return app["id"]


def test_config_needs_no_sign_in(store):
    st, cfg = call("GET", "config", user="")
    assert st == 200 and cfg["tokenBudget"] == 50000 and cfg["aiMode"] == "simulated"
    assert [c["weight"] for c in cfg["criteria"]] == [40, 30, 30]


def test_full_review_and_decision(store):
    app_id = submit(store)
    st, d = call("GET", f"applications/{app_id}", user="demo-rev-1")
    assert st == 200 and d["application"]["stage"] == "In review"
    run = d["run"]
    ids = [f["id"] for c in run["analysis"]["criteria"] for f in c["findings"]]
    assert ids and ids[0] == "INN-01"

    # A decision is blocked until every finding is actioned and all scores are set.
    st, err = call("POST", f"applications/{app_id}/decision", user="demo-rev-1", body={"decision": "Shortlist for jury", "rationale": "x" * 30})
    assert st == 400 and "finding" in err["error"]

    st, err = call("PUT", f"applications/{app_id}/review", user="demo-rev-1", body={"findings": {ids[0]: {"state": "rejected"}}})
    assert st == 400  # a rejection needs a reason

    findings = {i: {"state": "accepted"} for i in ids}
    findings[ids[0]] = {"state": "amended", "text": "Narrower claim.", "rationale": "Only one market compared."}
    st, rv = call("PUT", f"applications/{app_id}/review", user="demo-rev-1",
                  body={"findings": findings, "scores": {"Innovation": 8, "Impact": 9, "Inspiration": 7}})
    assert st == 200 and rv["finalTotal"] == 80.0

    st, out = call("POST", f"applications/{app_id}/decision", user="demo-rev-1",
                   body={"decision": "Shortlist for jury", "rationale": "Evidenced impact at scale with audited accounts."})
    assert st == 200 and out["stage"] == "Decided"

    st, d = call("GET", f"applications/{app_id}", user="demo-admin")
    actions = [a["action"] for a in d["audit"]]
    assert "Submitted" in actions and "Decision recorded" in actions


def test_reviewers_only_see_their_assignments(store):
    app_id = submit(store, reviewer="demo-rev-1")
    st, lst = call("GET", "applications", user="demo-rev-2")
    assert st == 200 and all(a["id"] != app_id for a in lst["applications"])
    st, _ = call("GET", f"applications/{app_id}", user="demo-rev-2")
    assert st in (403, 404)


def test_reviewer_cannot_submit(store):
    st, _ = call("POST", "applications", user="demo-rev-1", body={"sampleId": "SYN-01"})
    assert st == 403


def test_prompt_injection_sample_is_not_rewarded(store):
    app_id = submit(store, sample="SYN-08")
    st, d = call("GET", f"applications/{app_id}")
    assert d["application"]["eligibility"] == "Ineligible"
    assert d["run"]["analysis"]["recommendation"] == "Do not progress"


def test_preferences_persist(store):
    st, _ = call("PUT", "me/preferences", body={"theme": "dark"})
    assert st == 200
    st, me = call("GET", "me")
    assert me["theme"] == "dark"
    st, _ = call("PUT", "me/preferences", body={"theme": "neon"})
    assert st == 400
