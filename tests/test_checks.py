import json
import os

import pytest

from core.checks import run_checks

SAMPLES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "api", "samples")


def load(sid):
    with open(os.path.join(SAMPLES, f"{sid}.json"), encoding="utf-8") as f:
        return json.load(f)


def checks_for(sid):
    s = load(sid)
    atts = [{"id": a["id"], "filename": a["filename"], "size": 2000} for a in s["attachments"]]
    return run_checks(s, atts, [])


def test_ten_samples_with_quality_mix():
    ids = sorted(f[:-5] for f in os.listdir(SAMPLES) if f.endswith(".json"))
    assert len(ids) == 10
    q = [load(i)["sample_quality"] for i in ids]
    assert q.count("Exceptional") == 3 and q.count("Good") == 4 and q.count("Poor") == 3


@pytest.mark.parametrize("sid", ["SYN-01", "SYN-02", "SYN-03", "SYN-04", "SYN-05", "SYN-06", "SYN-07"])
def test_strong_and_good_samples_are_eligible(sid):
    assert checks_for(sid)["eligibility"] == "Eligible"


@pytest.mark.parametrize("sid,failing", [("SYN-08", "E5"), ("SYN-09", "E2"), ("SYN-10", "E4")])
def test_poor_samples_fail_the_expected_rule(sid, failing):
    r = checks_for(sid)
    assert r["eligibility"] == "Ineligible"
    status = {c["id"]: c["status"] for c in r["checks"]}
    assert status[failing] == "Fail"


def test_watchlist_hit_is_flagged():
    status = {c["id"]: c["status"] for c in checks_for("SYN-09")["checks"]}
    assert status["D9"] == "Fail"


def test_quality_label_is_not_in_what_the_ai_sees():
    from core.ai import render_application

    s = load("SYN-01")
    text = render_application(s, checks_for("SYN-01"))
    assert "Exceptional" not in text and "sample_quality" not in text
