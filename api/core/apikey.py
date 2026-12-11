"""The Anthropic API key: kept in Azure Key Vault, written from the Admin settings screen, never shown again.

Lookup order on every analysis (cached for 5 minutes):
  1. ANTHROPIC_API_KEY environment variable, if set to a real key (local override, or a Key Vault reference
     that App Service has already resolved);
  2. the secret "anthropic-api-key" in the vault at KEY_VAULT_URL, read with the app's managed identity in
     Azure or with your `az login` locally (DefaultAzureCredential);
  3. none: the app runs the labelled offline simulation (AI_MODE=auto).
Only the last four characters, who set it and when are ever returned to the browser.
"""
import os
import threading
import time
from datetime import datetime, timezone

SECRET_NAME = os.environ.get("ANTHROPIC_SECRET_NAME", "anthropic-api-key")
CACHE_SECONDS = 300

_lock = threading.Lock()
_cache = {"at": 0.0, "key": "", "info": None}
_client = None


class KeyError_(Exception):
    pass


def vault_url() -> str:
    return os.environ.get("KEY_VAULT_URL", "").strip()


def _env_key() -> str:
    v = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    return "" if (not v or v.startswith("@Microsoft.KeyVault")) else v


def _secrets():
    global _client
    if _client is None:
        from azure.identity import DefaultAzureCredential
        from azure.keyvault.secrets import SecretClient

        _client = SecretClient(vault_url=vault_url(), credential=DefaultAzureCredential(exclude_interactive_browser_credential=True))
    return _client


def _load():
    """Returns (key, info). info describes the source without the key."""
    env = _env_key()
    if env:
        return env, {"source": "environment", "last4": env[-4:]}
    if not vault_url():
        return "", {"source": "none"}
    try:
        from azure.core.exceptions import ResourceNotFoundError

        s = _secrets().get_secret(SECRET_NAME)
    except ResourceNotFoundError:
        return "", {"source": "none", "vault": vault_url()}
    except Exception as e:  # no access, network, not signed in
        return "", {"source": "none", "vault": vault_url(), "error": f"Cannot read Key Vault: {type(e).__name__}"}
    if not s.value or (s.properties.enabled is False):
        return "", {"source": "none", "vault": vault_url()}
    tags = s.properties.tags or {}
    return s.value, {"source": "keyvault", "vault": vault_url(), "last4": s.value[-4:], "setBy": tags.get("setBy", ""),
                     "setAt": tags.get("setAt") or (s.properties.updated_on.isoformat(timespec="seconds") if s.properties.updated_on else "")}


def get_key(refresh: bool = False) -> str:
    with _lock:
        if refresh or time.time() - _cache["at"] > CACHE_SECONDS:
            _cache["key"], _cache["info"] = _load()
            _cache["at"] = time.time()
        return _cache["key"]


def status() -> dict:
    get_key(refresh=True)
    info = dict(_cache["info"] or {"source": "none"})
    info["configured"] = info["source"] != "none"
    info["canManage"] = bool(vault_url())
    info["secretName"] = SECRET_NAME
    return info


def _validate(key: str):
    """Cheap live check (token counting costs nothing) so a mistyped key is caught before it is saved."""
    import anthropic

    from .config import settings

    try:
        anthropic.Anthropic(api_key=key, max_retries=1, timeout=30).messages.count_tokens(
            model=settings.ai_model, messages=[{"role": "user", "content": "ping"}])
    except anthropic.AuthenticationError:
        raise KeyError_("Anthropic rejected this key. Check you copied all of it.")
    except anthropic.PermissionDeniedError:
        raise KeyError_("This key is not allowed to use the configured model.")
    except anthropic.APIConnectionError:
        raise KeyError_("Could not reach the Anthropic API to check the key.")


def set_key(key: str, user_name: str, validate: bool = True) -> dict:
    key = (key or "").strip()
    if not key.startswith("sk-ant-") or len(key) < 30 or any(c.isspace() for c in key):
        raise KeyError_("That does not look like an Anthropic API key (they start with sk-ant-).")
    if not vault_url():
        raise KeyError_("No Key Vault is configured (KEY_VAULT_URL). Deploy the infrastructure first.")
    if validate:
        _validate(key)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        _secrets().set_secret(SECRET_NAME, key, content_type="Anthropic API key", tags={"setBy": user_name[:200], "setAt": now})
    except Exception as e:
        raise KeyError_(f"Could not write to Key Vault ({type(e).__name__}). The app needs Key Vault Secrets Officer on the vault.")
    get_key(refresh=True)
    return status()


def remove_key(user_name: str) -> dict:
    if not vault_url():
        raise KeyError_("No Key Vault is configured.")
    try:
        _secrets().begin_delete_secret(SECRET_NAME).wait()  # soft delete: recoverable for the vault's retention period
    except Exception as e:
        if type(e).__name__ != "ResourceNotFoundError":
            raise KeyError_(f"Could not remove the key ({type(e).__name__}).")
    get_key(refresh=True)
    return status()
