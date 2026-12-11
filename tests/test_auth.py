import pytest

from core import auth


def test_demo_user_header():
    u = auth.authenticate({"x-demo-user": "demo-rev-1"})
    assert u.name == "Omar Haddad" and u.has(auth.ROLE_REVIEWER) and not u.has(auth.ROLE_INTAKE)


def test_entra_mode_rejects_missing_token(monkeypatch):
    monkeypatch.setattr(auth.settings, "auth_mode", "entra")
    with pytest.raises(auth.AuthError):
        auth.authenticate({"x-demo-user": "demo-admin"})  # the demo header is ignored outside demo mode


def test_entra_mode_rejects_garbage_token(monkeypatch):
    monkeypatch.setattr(auth.settings, "auth_mode", "entra")
    monkeypatch.setattr(auth.settings, "tenant_id", "00000000-0000-0000-0000-000000000000")
    monkeypatch.setattr(auth.settings, "client_id", "11111111-1111-1111-1111-111111111111")
    with pytest.raises(auth.AuthError):
        auth.authenticate({"authorization": "Bearer not-a-jwt"})
