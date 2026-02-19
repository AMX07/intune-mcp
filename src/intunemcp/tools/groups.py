"""Group membership tools."""

import time
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request, search_groups
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register group tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get Group Members")
    async def get_group_members(
        group_search_term: str,
        max_members: int = 100,
    ) -> dict[str, Any]:
        """Get all user members of a Microsoft Entra ID group by searching its name.

        Searches for groups matching the search term, then retrieves members.
        If multiple groups match, returns the list of matching groups to choose from.

        Args:
            group_search_term: Partial group name to search for (e.g., "engineering", "sales")
            max_members: Maximum number of members to return, 1-999 (default: 100)
        """
        start_time = time.time()
        endpoint = "/groups"

        try:
            logger.info(f"Searching for group matching: {group_search_term}")

            groups = await search_groups(group_search_term, max_results=5)

            if not groups:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_group_members",
                    endpoint=endpoint,
                    parameters={"group_search_term": group_search_term},
                    error=f"No groups found matching: {group_search_term}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": False,
                    "message": f"No groups found matching '{group_search_term}'",
                    "groups": [],
                    "members": [],
                }

            if len(groups) > 1:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_group_members",
                    endpoint=endpoint,
                    parameters={"group_search_term": group_search_term},
                    response_summary=f"Multiple groups found ({len(groups)}), returning list",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "message": f"Multiple groups found matching '{group_search_term}'. Please search with a more specific term.",
                    "matchingGroups": groups,
                    "members": [],
                    "totalMembers": 0,
                }

            group = groups[0]
            group_id = group["id"]
            client = get_graph_client()

            members_response = await client.groups.by_group_id(group_id).members.get()
            duration_ms = (time.time() - start_time) * 1000

            if not members_response or not members_response.value:
                log_api_request(
                    operation="get_group_members",
                    endpoint=f"/groups/{group_id}/members",
                    parameters={"group_search_term": group_search_term, "group_id": group_id},
                    response_summary=f"No members found in group {group['displayName']}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "group": group,
                    "members": [],
                    "totalMembers": 0,
                    "message": f"No members found in group '{group['displayName']}'",
                }

            members = []
            for member in members_response.value:
                if hasattr(member, "user_principal_name") and member.user_principal_name:
                    members.append({
                        "id": member.id,
                        "displayName": member.display_name,
                        "userPrincipalName": member.user_principal_name,
                        "mail": getattr(member, "mail", None),
                        "jobTitle": getattr(member, "job_title", None),
                    })
                    if len(members) >= max_members:
                        break

            has_more = (
                len(members_response.value) > len(members)
                or members_response.odata_next_link is not None
            )

            log_api_request(
                operation="get_group_members",
                endpoint=f"/groups/{group_id}/members",
                parameters={
                    "group_search_term": group_search_term,
                    "group_id": group_id,
                    "max_members": max_members,
                },
                response_summary=f"Found {len(members)} members in group {group['displayName']}",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "group": group,
                "members": members,
                "totalMembers": len(members),
                "hasMore": has_more,
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error getting group members: {e}")
            log_api_request(
                operation="get_group_members",
                endpoint=endpoint,
                parameters={"group_search_term": group_search_term},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
