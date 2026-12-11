import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "api"))

# Tests run fully offline: local JSON store, demo sign-in, simulated AI, analysis inline (synchronous below).
os.environ.update({"STORAGE_MODE": "local", "AUTH_MODE": "demo", "AI_MODE": "auto", "PROCESS_INLINE": "false"})
os.environ.pop("ANTHROPIC_API_KEY", None)

import pytest  # noqa: E402


@pytest.fixture()
def store(tmp_path, monkeypatch):
    from core import service, store as st

    s = st.LocalStore(str(tmp_path))
    st.set_store(s)
    jobs = []
    monkeypatch.setattr(s, "enqueue", lambda msg: jobs.append(msg))
    s.jobs = jobs
    yield s
    st.set_store(None)


def call(method, route, user="demo-admin", body=None):
    import json
    from core import service

    status, payload, _ = service.dispatch(method, route, {"x-demo-user": user}, json.dumps(body).encode() if body is not None else b"")
    return status, payload


def drain(store):
    from core import service

    while store.jobs:
        service.process_analysis(store.jobs.pop(0))
