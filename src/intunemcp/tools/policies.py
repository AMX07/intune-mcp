"""Conditional access policy tools."""

import time
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request
from intunemcp.tools import READ_ONLY


def _serialize_conditions(conditions) -> dict[str, Any] | None:
    """Serialize conditional access policy conditions."""
    if not conditions:
        return None

    result: dict[str, Any] = {}

    if conditions.users:
        users = conditions.users
        result["users"] = {
            "includeUsers": users.include_users,
            "excludeUsers": users.exclude_users,
            "includeGroups": users.include_groups,
            "excludeGroups": users.exclude_groups,
            "includeRoles": users.include_roles,
            "excludeRoles": users.exclude_roles,
        }

    if conditions.applications:
        apps = conditions.applications
        result["applications"] = {
            "includeApplications": apps.include_applications,
            "excludeApplications": apps.exclude_applications,
        }

    if conditions.platforms:
        platforms = conditions.platforms
        result["platforms"] = {
            "includePlatforms": (
                [p.value for p in platforms.include_platforms]
                if platforms.include_platforms
                else None
            ),
            "excludePlatforms": (
                [p.value for p in platforms.exclude_platforms]
                if platforms.exclude_platforms
                else None
            ),
        }

    if conditions.locations:
        locations = conditions.locations
        result["locations"] = {
            "includeLocations": locations.include_locations,
            "excludeLocations": locations.exclude_locations,
        }

    if conditions.client_app_types:
        result["clientAppTypes"] = [t.value for t in conditions.client_app_types]

    if conditions.sign_in_risk_levels:
        result["signInRiskLevels"] = [r.value for r in conditions.sign_in_risk_levels]

    if conditions.user_risk_levels:
        result["userRiskLevels"] = [r.value for r in conditions.user_risk_levels]

    return result


def _serialize_grant_controls(grant_controls) -> dict[str, Any] | None:
    """Serialize conditional access grant controls."""
    if not grant_controls:
        return None

    return {
        "operator": grant_controls.operator,
        "builtInControls": (
            [c.value for c in grant_controls.built_in_controls]
            if grant_controls.built_in_controls
            else None
        ),
    }


def register(mcp) -> None:
    """Register conditional access policy tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get Conditional Access Policies")
    async def get_conditional_access_policies(
        policy_name: str = "",
        max_results: int = 50,
    ) -> dict[str, Any]:
        """List Entra ID conditional access policies, optionally filtered by name.

        Returns conditional access policies that control how and when users can
        access cloud apps (e.g., require MFA, block risky sign-ins, require compliant devices).

        Args:
            policy_name: Optional partial name filter (e.g., "MFA", "Block"). Leave empty for all policies.
            max_results: Maximum number of policies to return, 1-200 (default: 50)
        """
        from msgraph.generated.identity.conditional_access.policies.policies_request_builder import (
            PoliciesRequestBuilder,
        )

        start_time = time.time()
        endpoint = "/identity/conditionalAccess/policies"

        try:
            logger.info(f"Fetching conditional access policies (filter: '{policy_name}')")
            client = get_graph_client()

            filter_string = (
                f"startswith(displayName, '{policy_name}')" if policy_name else None
            )

            query_params = PoliciesRequestBuilder.PoliciesRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "displayName", "description", "state",
                    "createdDateTime", "modifiedDateTime",
                    "conditions", "grantControls",
                ],
                top=min(max_results, 200),
                orderby=["displayName"],
            )
            config = PoliciesRequestBuilder.PoliciesRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            response = await client.identity.conditional_access.policies.get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not response or not response.value:
                log_api_request(
                    operation="get_conditional_access_policies",
                    endpoint=endpoint,
                    parameters={"policy_name": policy_name},
                    response_summary="No conditional access policies found",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "policies": [],
                    "totalCount": 0,
                    "message": (
                        "No conditional access policies found"
                        f"{f' matching {policy_name!r}' if policy_name else ''}"
                    ),
                }

            policies = []
            for policy in response.value:
                policies.append({
                    "id": policy.id,
                    "displayName": policy.display_name,
                    "description": policy.description,
                    "state": policy.state.value if policy.state else None,
                    "createdDateTime": (
                        policy.created_date_time.isoformat()
                        if policy.created_date_time
                        else None
                    ),
                    "modifiedDateTime": (
                        policy.modified_date_time.isoformat()
                        if policy.modified_date_time
                        else None
                    ),
                    "conditions": _serialize_conditions(policy.conditions),
                    "grantControls": _serialize_grant_controls(policy.grant_controls),
                })

            log_api_request(
                operation="get_conditional_access_policies",
                endpoint=endpoint,
                parameters={"policy_name": policy_name},
                response_summary=f"Found {len(policies)} conditional access policies",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "policies": policies,
                "totalCount": len(policies),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error fetching conditional access policies: {e}")
            log_api_request(
                operation="get_conditional_access_policies",
                endpoint=endpoint,
                parameters={"policy_name": policy_name},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
