"""User profile and group membership tools."""

import time
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request, search_users
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register user tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Search User Profiles")
    async def get_user_profile(search_term: str) -> dict[str, Any]:
        """Search for and get user profile information from Microsoft Entra ID.

        Searches by partial match on display name, email, or UPN. Returns matching users
        with their profile details.

        Args:
            search_term: Partial name, email, or UPN to search for (e.g., "john", "john.doe", "john@")
        """
        start_time = time.time()
        endpoint = "/users"

        try:
            logger.info(f"Searching for users matching: {search_term}")

            users = await search_users(search_term)
            duration_ms = (time.time() - start_time) * 1000

            if not users:
                log_api_request(
                    operation="get_user_profile",
                    endpoint=endpoint,
                    parameters={"search_term": search_term},
                    error=f"No users found matching: {search_term}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": False,
                    "message": f"No users found matching '{search_term}'",
                    "users": [],
                    "totalCount": 0,
                }

            log_api_request(
                operation="get_user_profile",
                endpoint=endpoint,
                parameters={"search_term": search_term},
                response_summary=f"Found {len(users)} users matching '{search_term}'",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "users": users,
                "totalCount": len(users),
                "message": f"Found {len(users)} user(s) matching '{search_term}'",
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error searching users: {e}")
            log_api_request(
                operation="get_user_profile",
                endpoint=endpoint,
                parameters={"search_term": search_term},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}

    @mcp.tool(annotations=READ_ONLY, title="Get User Group Memberships")
    async def get_user_group_memberships(user_search_term: str) -> dict[str, Any]:
        """List all groups a user belongs to in Microsoft Entra ID.

        Searches for users matching the search term, then retrieves their group memberships.
        If multiple users match, returns the list of matching users to choose from.

        Args:
            user_search_term: Partial name or email to search for (e.g., "john", "john.doe")
        """
        start_time = time.time()
        endpoint = "/users/{id}/memberOf"

        try:
            logger.info(f"Searching for group memberships for user matching: {user_search_term}")

            users = await search_users(user_search_term, max_results=5)

            if not users:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_user_group_memberships",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    error=f"No users found matching: {user_search_term}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": False,
                    "message": f"No users found matching '{user_search_term}'",
                    "users": [],
                    "groups": [],
                }

            if len(users) > 1:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_user_group_memberships",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    response_summary=f"Multiple users found ({len(users)}), returning list",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "message": f"Multiple users found matching '{user_search_term}'. Please search with a more specific term.",
                    "matchingUsers": users,
                    "groups": [],
                    "totalGroups": 0,
                }

            user = users[0]
            user_id = user["id"]
            client = get_graph_client()

            member_of_response = await client.users.by_user_id(user_id).member_of.get()
            duration_ms = (time.time() - start_time) * 1000

            if not member_of_response or not member_of_response.value:
                log_api_request(
                    operation="get_user_group_memberships",
                    endpoint=f"/users/{user_id}/memberOf",
                    parameters={"user_search_term": user_search_term, "user_id": user_id},
                    response_summary=f"No group memberships found for {user['displayName']}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "user": user,
                    "groups": [],
                    "totalGroups": 0,
                    "message": f"No group memberships found for {user['displayName']}",
                }

            groups = []
            for member in member_of_response.value:
                odata_type = getattr(member, "odata_type", None)
                if odata_type == "#microsoft.graph.group":
                    groups.append({
                        "id": member.id,
                        "displayName": member.display_name,
                        "description": getattr(member, "description", None),
                        "mail": getattr(member, "mail", None),
                    })

            log_api_request(
                operation="get_user_group_memberships",
                endpoint=f"/users/{user_id}/memberOf",
                parameters={"user_search_term": user_search_term, "user_id": user_id},
                response_summary=f"Found {len(groups)} groups for {user['displayName']}",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "user": user,
                "groups": groups,
                "totalGroups": len(groups),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error getting user group memberships: {e}")
            log_api_request(
                operation="get_user_group_memberships",
                endpoint=endpoint,
                parameters={"user_search_term": user_search_term},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
