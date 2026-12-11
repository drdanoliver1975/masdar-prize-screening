"""Sign-in and roles.

AUTH_MODE=entra (default): the browser signs in with MSAL.js and sends an Entra ID access token for this
API. We validate the signature against the tenant's published keys, the issuer, the audience and expiry,
and read the user's app roles from the "roles" claim.

AUTH_MODE=demo: the browser sends X-Demo-User with one of the demo personas below. For the local dev
server and tests only. The Bicep template never sets it.
"""
import threading
from dataclasses import dataclass, field

import jwt

from .config import settings

# Entra app roles defined on the app registration (see scripts/setup-entra.*).
ROLE_ADMIN = "Prize.Admin"
ROLE_INTAKE = "Prize.Intake"
ROLE_REVIEWER = "Prize.Reviewer"
ALL_ROLES = [ROLE_ADMIN, ROLE_INTAKE, ROLE_REVIEWER]

ROLE_LABELS = {ROLE_ADMIN: "Admin", ROLE_INTAKE: "Intake officer", ROLE_REVIEWER: "Reviewer"}

DEMO_USERS = [
    {"oid": "demo-admin", "name": "Dr Dan Oliver", "email": "dan.oliver@prize-demo.example", "jobTitle": "Programme director (prototype admin)", "roles": [ROLE_ADMIN, ROLE_INTAKE, ROLE_REVIEWER]},
    {"oid": "demo-intake", "name": "Mariam Al Hosani", "email": "mariam.alhosani@prize-demo.example", "jobTitle": "Applications officer", "roles": [ROLE_INTAKE]},
    {"oid": "demo-rev-1", "name": "Omar Haddad", "email": "omar.haddad@prize-demo.example", "jobTitle": "Due diligence reviewer", "roles": [ROLE_REVIEWER]},
    {"oid": "demo-rev-2", "name": "Priya Raman", "email": "priya.raman@prize-demo.example", "jobTitle": "Due diligence reviewer", "roles": [ROLE_REVIEWER]},
]


class AuthError(Exception):
    def __init__(self, message, status=401):
        super().__init__(message)
        self.status = status


@dataclass
class User:
    oid: str
    name: str
    email: str
    roles: list = field(default_factory=list)
    jobTitle: str = ""

    def has(self, *roles) -> bool:
        return ROLE_ADMIN in self.roles or any(r in self.roles for r in roles)

    @property
    def is_admin(self) -> bool:
        return ROLE_ADMIN in self.roles

    def public(self) -> dict:
        return {"oid": self.oid, "name": self.name, "email": self.email, "roles": self.roles, "jobTitle": self.jobTitle,
                "roleLabels": [ROLE_LABELS.get(r, r) for r in self.roles]}


_jwks = None
_jwks_lock = threading.Lock()


def _jwks_client():
    global _jwks
    if _jwks is None:
        with _jwks_lock:
            if _jwks is None:
                _jwks = jwt.PyJWKClient(f"https://login.microsoftonline.com/{settings.tenant_id}/discovery/v2.0/keys", cache_keys=True)
    return _jwks


def _validate_entra(token: str) -> User:
    if not settings.tenant_id or not settings.client_id:
        raise AuthError("Server is not configured for Entra ID (ENTRA_TENANT_ID / ENTRA_CLIENT_ID)", 500)
    try:
        key = _jwks_client().get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token, key, algorithms=["RS256"],
            audience=[settings.client_id, f"api://{settings.client_id}"],
            issuer=[f"https://login.microsoftonline.com/{settings.tenant_id}/v2.0", f"https://sts.windows.net/{settings.tenant_id}/"],
            options={"require": ["exp", "iat", "aud", "iss"]},
        )
    except jwt.PyJWTError as e:
        raise AuthError(f"Invalid token: {e}")
    if claims.get("tid") and claims["tid"] != settings.tenant_id:
        raise AuthError("Token from another tenant")
    roles = [r for r in claims.get("roles", []) if r in ALL_ROLES]
    if not roles:
        raise AuthError("You are signed in but have no role in this app. Ask an admin to assign you a Prize role in Entra ID.", 403)
    return User(
        oid=claims.get("oid") or claims.get("sub"),
        name=claims.get("name") or claims.get("preferred_username", "User"),
        email=claims.get("preferred_username") or claims.get("upn") or claims.get("email", ""),
        roles=roles,
    )


def authenticate(headers) -> User:
    """headers: case-insensitive mapping (azure.functions HttpRequest.headers or similar)."""
    if settings.auth_mode == "demo":
        oid = headers.get("x-demo-user") or DEMO_USERS[0]["oid"]
        u = next((d for d in DEMO_USERS if d["oid"] == oid), None)
        if not u:
            raise AuthError("Unknown demo user")
        return User(**u)
    auth = headers.get("authorization") or ""
    if not auth.lower().startswith("bearer "):
        raise AuthError("Sign in required")
    return _validate_entra(auth[7:].strip())
