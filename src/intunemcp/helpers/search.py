"""User and group search helpers using Microsoft Graph API."""

from typing import Any

from msgraph.generated.groups.groups_request_builder import GroupsRequestBuilder
from msgraph.generated.users.users_request_builder import UsersRequestBuilder

from intunemcp.graph_client import get_graph_client
from intunemcp.helpers.serializers import serialize_user


async def search_users(search_term: str, max_results: int = 10) -> list[dict[str, Any]]:
    """Search for users by display name or email (partial match)."""
    client = get_graph_client()

    query_params = UsersRequestBuilder.UsersRequestBuilderGetQueryParameters(
        filter=(
            f"startswith(displayName, '{search_term}') or "
            f"startswith(userPrincipalName, '{search_term}') or "
            f"startswith(mail, '{search_term}')"
        ),
        select=[
            "id", "displayName", "userPrincipalName", "mail",
            "jobTitle", "department", "officeLocation",
        ],
        top=max_results,
    )
    config = UsersRequestBuilder.UsersRequestBuilderGetRequestConfiguration(
        query_parameters=query_params
    )

    users_response = await client.users.get(request_configuration=config)

    if not users_response or not users_response.value:
        return []

    return [serialize_user(u) for u in users_response.value]


async def search_groups(search_term: str, max_results: int = 10) -> list[dict[str, Any]]:
    """Search for groups by display name (partial match)."""
    client = get_graph_client()

    query_params = GroupsRequestBuilder.GroupsRequestBuilderGetQueryParameters(
        filter=f"startswith(displayName, '{search_term}')",
        select=["id", "displayName", "description", "mail"],
        top=max_results,
    )
    config = GroupsRequestBuilder.GroupsRequestBuilderGetRequestConfiguration(
        query_parameters=query_params
    )

    groups_response = await client.groups.get(request_configuration=config)

    if not groups_response or not groups_response.value:
        return []

    return [
        {
            "id": g.id,
            "displayName": g.display_name,
            "description": g.description,
            "mail": g.mail,
        }
        for g in groups_response.value
    ]
