"""Claude integration, tested with a fake client so no API call (or key) is needed."""
import json
import sys
import types

from core import ai
from core.config import settings


def fake_result():
    crit = [{"criterion": k, "suggested_score": 12 if k == "Impact" else 7, "confidence": "Medium", "rationale": "r",
             "strengths": [], "weaknesses": [], "findings": [{"indicator": "i", "finding": "f", "assessment": "Supported", "evidence_refs": ["I1"], "quote": "q"}]}
            for k in ("Inspiration", "Innovation", "Impact")]
    return {"summary": "s", "criteria": crit, "claims": [{"claim": "c", "status": "Supported", "evidence_refs": [], "note": ""}], "gaps": [],
            "red_flags": [], "questions_for_applicant": [], "recommendation": "Shortlist for jury", "recommendation_reason": "r"}


class FakeClient:
    calls = []

    def __init__(self, **kw):
        outer = self

        class Messages:
            def count_tokens(self, **kw):
                n = sum(len(json.dumps(b)) for b in kw["messages"][0]["content"]) // 4
                return types.SimpleNamespace(input_tokens=n)

            def create(self, **kw):
                FakeClient.calls.append(kw)
                usage = types.SimpleNamespace(input_tokens=21000, output_tokens=6000, cache_read_input_tokens=0, cache_creation_input_tokens=1500)
                return types.SimpleNamespace(stop_reason="end_turn", model=kw["model"], usage=usage,
                                             content=[types.SimpleNamespace(type="text", text=json.dumps(fake_result()))])

        self.messages = Messages()
        self.beta = types.SimpleNamespace(messages=Messages())


def test_claude_request_shape_and_budget(monkeypatch):
    import anthropic

    FakeClient.calls = []
    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    big = {"id": "A1", "filename": "a.pdf", "title": "Big", "text": "word " * 200000}  # ~250k tokens by the fake count
    small = {"id": "A2", "filename": "b.pdf", "title": "Small", "text": "short evidence"}
    app = {"organisation": {"name": "X"}, "category": "Water", "solution": {}, "answers": {}}
    out = ai._analyse_claude(app, {"checks": [], "eligibility": "Eligible"}, [big, small])

    req = FakeClient.calls[-1]
    assert req["model"] == settings.ai_model == "claude-opus-5-5"
    assert req["max_tokens"] == settings.ai_max_output_tokens
    assert req["output_config"]["format"]["type"] == "json_schema"
    assert req["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert "temperature" not in req and "thinking" not in req
    assert out["meta"]["trimmed_attachments"] == ["A1"]  # dropped to stay inside the 50k budget
    assert out["meta"]["counted_input_tokens"] <= settings.ai_token_budget - settings.ai_max_output_tokens
    assert out["meta"]["usage"]["total_tokens"] == 28500
    # Scores are clamped and findings get stable ids in criteria order.
    crit = out["result"]["criteria"]
    assert [c["criterion"] for c in crit] == ["Innovation", "Impact", "Inspiration"]
    assert crit[1]["suggested_score"] == 10
    assert crit[0]["findings"][0]["id"] == "INN-01" and out["result"]["claims"][0]["id"] == "CL-01"


def test_refusal_is_reported(monkeypatch):
    import anthropic

    class Refuser(FakeClient):
        def __init__(self, **kw):
            super().__init__(**kw)
            self.beta.messages.create = lambda **k: types.SimpleNamespace(stop_reason="refusal", content=[], usage=None, model="m")
            self.messages.create = self.beta.messages.create

    monkeypatch.setattr(anthropic, "Anthropic", Refuser)
    try:
        ai._analyse_claude({"organisation": {}, "solution": {}, "answers": {}}, {"checks": []}, [])
    except RuntimeError as e:
        assert "declined" in str(e)
    else:
        raise AssertionError("expected a RuntimeError")


def test_cost_estimate_uses_current_prices():
    assert ai._cost({"input_tokens": 1_000_000, "output_tokens": 0}) == 4.0
    assert ai._cost({"input_tokens": 0, "output_tokens": 1_000_000}) == 20.0
