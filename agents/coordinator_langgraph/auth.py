"""Bearer tokens for the two remote agents.

Foundry: Entra ID token from the managed identity (or `az login` locally).
Agent Engine: Google token. In Azure the managed identity's Entra token is
exchanged at Google STS (Workload Identity Federation); locally gcloud ADC is used.
"""

import functools
import os
import threading

import httpx
from azure.identity import DefaultAzureCredential, ManagedIdentityCredential

from agents.coordinator_langgraph import trace

GOOGLE_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
FOUNDRY_SCOPE = "https://ai.azure.com/.default"


@functools.cache  # one credential per process, so its token cache is shared
def azure_credential():
    client_id = os.getenv("AZURE_CLIENT_ID")
    if os.getenv("CONTAINER_APP_NAME") and client_id:
        return ManagedIdentityCredential(client_id=client_id)
    return DefaultAzureCredential(process_timeout=60)


class BearerAuth(httpx.Auth):
    def __init__(self, get_token, description: str = "bearer token") -> None:
        self._get_token = get_token
        self.description = description

    def __str__(self) -> str:
        return self.description

    def auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self._get_token()}"
        yield request


@functools.cache
def foundry_auth() -> BearerAuth:
    credential = azure_credential()
    kind = "managed identity" if isinstance(credential, ManagedIdentityCredential) else "developer sign-in"
    return BearerAuth(
        lambda: credential.get_token(FOUNDRY_SCOPE).token,
        f"Entra ID token for {FOUNDRY_SCOPE} ({kind})",
    )


class _AzureSubjectTokenSupplier:
    """Entra ID token for the WIF audience; Google STS swaps it for a Google token."""

    def __init__(self, audience: str) -> None:
        self._credential = azure_credential()
        self._scope = f"{audience}/.default"

    def get_subject_token(self, context, request):
        return self._credential.get_token(self._scope).token


def _google_credentials():
    import google.auth
    from google.auth import identity_pool

    provider = os.getenv("GCP_WIF_PROVIDER", "").strip()
    if not provider:
        credentials, _ = google.auth.default(scopes=[GOOGLE_SCOPE])
        return credentials

    return identity_pool.Credentials(
        audience=f"//iam.googleapis.com/{provider}",
        subject_token_type="urn:ietf:params:oauth:token-type:jwt",
        token_url="https://sts.googleapis.com/v1/token",
        subject_token_supplier=_AzureSubjectTokenSupplier(os.environ["GCP_WIF_ENTRA_AUDIENCE"]),
        scopes=[GOOGLE_SCOPE],
    )


@functools.cache
def google_auth() -> BearerAuth:
    from google.auth.transport.requests import Request

    credentials = _google_credentials()
    federated = bool(os.getenv("GCP_WIF_PROVIDER", "").strip())
    lock = threading.Lock()

    def get_token() -> str:
        with lock:
            if not credentials.valid:
                credentials.refresh(Request())
                if federated:
                    trace.event(
                        "coordinator", None, "auth",
                        "Workload Identity Federation: Entra ID token exchanged at Google STS",
                        {"provider": os.environ["GCP_WIF_PROVIDER"], "entra_audience": os.environ["GCP_WIF_ENTRA_AUDIENCE"]},
                    )
            return credentials.token

    description = (
        "Google access token from Workload Identity Federation (Azure managed identity)"
        if federated else "Google access token (gcloud application-default credentials)"
    )
    return BearerAuth(get_token, description)
