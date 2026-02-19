"""Microsoft Graph client singleton."""

from azure.identity import ClientSecretCredential
from msgraph import GraphServiceClient

from intunemcp.config import AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_TENANT_ID

_client: GraphServiceClient | None = None


def get_graph_client() -> GraphServiceClient:
    """Return a singleton GraphServiceClient instance."""
    global _client
    if _client is None:
        credential = ClientSecretCredential(
            tenant_id=AZURE_TENANT_ID,
            client_id=AZURE_CLIENT_ID,
            client_secret=AZURE_CLIENT_SECRET,
        )
        _client = GraphServiceClient(
            credentials=credential,
            scopes=["https://graph.microsoft.com/.default"],
        )
    return _client
