"""Managed application tools."""

import time
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register managed app tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get Managed Apps")
    async def get_managed_apps(
        app_name: str = "",
        max_results: int = 50,
    ) -> dict[str, Any]:
        """List Intune-managed applications, optionally filtered by name.

        Returns mobile apps managed through Intune, including their type
        (e.g., iOS store app, Windows MSI, web app), publisher, and assignment status.

        Args:
            app_name: Optional partial name filter (e.g., "Teams", "Outlook"). Leave empty for all apps.
            max_results: Maximum number of apps to return, 1-200 (default: 50)
        """
        from msgraph.generated.device_app_management.mobile_apps.mobile_apps_request_builder import (
            MobileAppsRequestBuilder,
        )

        start_time = time.time()
        endpoint = "/deviceAppManagement/mobileApps"

        try:
            logger.info(f"Fetching managed apps (filter: '{app_name}')")
            client = get_graph_client()

            filter_string = (
                f"startswith(displayName, '{app_name}')" if app_name else None
            )

            query_params = MobileAppsRequestBuilder.MobileAppsRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "displayName", "description", "publisher",
                    "createdDateTime", "lastModifiedDateTime",
                    "isFeatured", "publishingState",
                ],
                top=min(max_results, 200),
                orderby=["displayName"],
            )
            config = MobileAppsRequestBuilder.MobileAppsRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            response = await client.device_app_management.mobile_apps.get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not response or not response.value:
                log_api_request(
                    operation="get_managed_apps",
                    endpoint=endpoint,
                    parameters={"app_name": app_name},
                    response_summary="No managed apps found",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "apps": [],
                    "totalCount": 0,
                    "message": f"No managed apps found{f' matching {app_name!r}' if app_name else ''}",
                }

            apps = []
            for app in response.value:
                apps.append({
                    "id": app.id,
                    "displayName": app.display_name,
                    "description": app.description,
                    "appType": app.odata_type,
                    "publisher": app.publisher,
                    "isFeatured": app.is_featured,
                    "publishingState": (
                        app.publishing_state.value if app.publishing_state else None
                    ),
                    "createdDateTime": (
                        app.created_date_time.isoformat() if app.created_date_time else None
                    ),
                    "lastModifiedDateTime": (
                        app.last_modified_date_time.isoformat()
                        if app.last_modified_date_time
                        else None
                    ),
                })

            log_api_request(
                operation="get_managed_apps",
                endpoint=endpoint,
                parameters={"app_name": app_name},
                response_summary=f"Found {len(apps)} managed apps",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "apps": apps,
                "totalCount": len(apps),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error fetching managed apps: {e}")
            log_api_request(
                operation="get_managed_apps",
                endpoint=endpoint,
                parameters={"app_name": app_name},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
