"""Runtime settings, read from environment variables (Function App settings or local.settings.json).

Nothing secret has a default here. The Anthropic API key comes from ANTHROPIC_API_KEY, which in
Azure is a Key Vault reference set by the deployment script.
"""
import os


def _bool(name: str, default: bool = False) -> bool:
    v = os.environ.get(name)
    if v is None:
        return default
    return v.strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


class Settings:
    # Storage. Either a connection string (local Azurite / dev) or an account name with managed identity (Azure).
    storage_connection_string = os.environ.get("STORAGE_CONNECTION_STRING", "")
    storage_account_name = os.environ.get("STORAGE_ACCOUNT_NAME", "")
    # "azure" uses Tables, Blobs and Queues. "local" writes JSON files under .localdata (tests and the dev server only).
    storage_mode = os.environ.get("STORAGE_MODE", "azure" if (os.environ.get("STORAGE_CONNECTION_STRING") or os.environ.get("STORAGE_ACCOUNT_NAME")) else "local")
    local_data_dir = os.environ.get("LOCAL_DATA_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), ".localdata"))
    blob_container = os.environ.get("BLOB_CONTAINER", "applications")
    queue_name = os.environ.get("ANALYSIS_QUEUE", "analysis-jobs")
    table_prefix = os.environ.get("TABLE_PREFIX", "zsp")
    # Run analysis in-process instead of through the queue (dev server and tests).
    process_inline = _bool("PROCESS_INLINE", False)

    # Identity. "entra" validates Entra ID access tokens. "demo" trusts an X-Demo-User header and must never be used in Azure.
    auth_mode = os.environ.get("AUTH_MODE", "entra")
    tenant_id = os.environ.get("ENTRA_TENANT_ID", "")
    client_id = os.environ.get("ENTRA_CLIENT_ID", "")       # app registration that exposes the API
    api_scope = os.environ.get("ENTRA_API_SCOPE", "")       # e.g. api://<client-id>/access_as_user (sent to the browser)

    # AI. "anthropic" calls the Claude API. "simulated" uses a local heuristic (no key needed, clearly labelled).
    # "auto" uses anthropic when a key is present, otherwise simulated.
    ai_mode = os.environ.get("AI_MODE", "auto")
    ai_model = os.environ.get("AI_MODEL", "claude-opus-5-5")
    ai_effort = os.environ.get("AI_EFFORT", "medium")
    ai_max_output_tokens = _int("AI_MAX_OUTPUT_TOKENS", 20000)
    ai_token_budget = _int("AI_TOKEN_BUDGET", 50000)       # planning budget per application analysis
    ai_use_fallbacks = _bool("AI_USE_FALLBACKS", True)      # server-side refusal fallback (Claude API only)
    # USD per million tokens, used for the cost estimate shown in the UI. Defaults are Claude Opus 5.5 list prices.
    price_input = float(os.environ.get("AI_PRICE_INPUT_PER_MTOK", "4.00"))
    price_output = float(os.environ.get("AI_PRICE_OUTPUT_PER_MTOK", "20.00"))
    price_cache_read = float(os.environ.get("AI_PRICE_CACHE_READ_PER_MTOK", "0.20"))
    price_cache_write = float(os.environ.get("AI_PRICE_CACHE_WRITE_PER_MTOK", "5.00"))

    # Prize rules
    prize_cycle = os.environ.get("PRIZE_CYCLE", "2027")
    prize_amount_usd = _int("PRIZE_AMOUNT_USD", 600000)
    sme_max_employees = _int("SME_MAX_EMPLOYEES", 250)

    @staticmethod
    def anthropic_key() -> str:
        from .apikey import get_key  # environment override, then Key Vault (cached)

        return get_key()

    @classmethod
    def effective_ai_mode(cls) -> str:
        if cls.ai_mode == "auto":
            return "anthropic" if cls.anthropic_key() else "simulated"
        return cls.ai_mode


settings = Settings()
