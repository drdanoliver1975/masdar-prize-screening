"""Key Vault handling of the Anthropic key, with a fake vault (no Azure needed)."""
import types

import pytest

from conftest import call
from core import apikey


class FakeVault:
    def __init__(self):
        self.secret = None

    def get_secret(self, name):
        from azure.core.exceptions import ResourceNotFoundError

        if not self.secret:
            raise ResourceNotFoundError("nope")
        return self.secret

    def set_secret(self, name, value, content_type=None, tags=None):
        self.secret = types.SimpleNamespace(value=value, properties=types.SimpleNamespace(enabled=True, tags=tags, updated_on=None))

    def begin_delete_secret(self, name):
        self.secret = None
        return types.SimpleNamespace(wait=lambda: None)


@pytest.fixture()
def vault(monkeypatch, store):
    v = FakeVault()
    monkeypatch.setenv("KEY_VAULT_URL", "https://kv-test.vault.azure.net/")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(apikey, "_client", v)
    monkeypatch.setattr(apikey, "_validate", lambda k: None)
    apikey.get_key(refresh=True)
    yield v
    apikey._cache.update({"at": 0.0, "key": "", "info": None})


KEY = "sk-ant-api03-" + "x" * 40 + "WXYZ"


def test_admin_saves_key_and_it_is_never_returned(vault):
    st, s = call("GET", "settings/ai-key")
    assert st == 200 and s["configured"] is False and s["canManage"] is True
    st, s = call("PUT", "settings/ai-key", body={"key": KEY})
    assert st == 200 and s["source"] == "keyvault" and s["last4"] == "WXYZ" and s["setBy"] == "Dr Dan Oliver"
    assert KEY not in str(s)
    assert vault.secret.value == KEY
    st, cfg = call("GET", "config", user="")
    assert cfg["aiMode"] == "anthropic"


def test_bad_key_is_rejected(vault):
    st, err = call("PUT", "settings/ai-key", body={"key": "hello"})
    assert st == 400 and vault.secret is None


def test_only_admins_manage_the_key(vault):
    assert call("GET", "settings/ai-key", user="demo-intake")[0] == 403
    assert call("PUT", "settings/ai-key", user="demo-rev-1", body={"key": KEY})[0] == 403


def test_remove_falls_back_to_simulation(vault):
    call("PUT", "settings/ai-key", body={"key": KEY})
    st, s = call("POST", "settings/ai-key/remove")
    assert st == 200 and s["configured"] is False
    assert call("GET", "config", user="")[1]["aiMode"] == "simulated"


def test_environment_key_overrides_vault(vault, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", KEY)
    assert apikey.get_key(refresh=True) == KEY
    monkeypatch.setenv("ANTHROPIC_API_KEY", "@Microsoft.KeyVault(VaultName=x;SecretName=y)")  # unresolved reference is ignored
    assert apikey.get_key(refresh=True) == ""
