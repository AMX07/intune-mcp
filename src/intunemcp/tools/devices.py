"""Device inventory tools."""

import time
from typing import Any

from msgraph.generated.device_management.managed_devices.managed_devices_request_builder import (
    ManagedDevicesRequestBuilder,
)

from intunemcp.config import logger
from intunemcp.helpers import log_api_request, search_users
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register device tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get User Devices")
    async def get_user_devices(
        user_search_term: str,
        operating_system: str = "Windows",
    ) -> dict[str, Any]:
        """Find Intune-managed devices for a user by searching their name or email.

        Searches for users matching the search term, then retrieves their Intune-managed devices.
        If multiple users match, returns the list of matching users to choose from.

        Args:
            user_search_term: Partial name or email to search for (e.g., "john", "john.doe")
            operating_system: Filter by OS - "Windows", "iOS", "Android", "macOS", or "all" (default: Windows)
        """
        from intunemcp.graph_client import get_graph_client

        start_time = time.time()
        endpoint = "/deviceManagement/managedDevices"

        try:
            logger.info(f"Searching for devices for user matching: {user_search_term}")

            users = await search_users(user_search_term, max_results=5)

            if not users:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_user_devices",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    error=f"No users found matching: {user_search_term}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": False,
                    "message": f"No users found matching '{user_search_term}'",
                    "users": [],
                    "devices": [],
                }

            if len(users) > 1:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_user_devices",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    response_summary=f"Multiple users found ({len(users)}), returning list",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "message": f"Multiple users found matching '{user_search_term}'. Please search with a more specific term.",
                    "matchingUsers": users,
                    "devices": [],
                    "totalDevices": 0,
                }

            user = users[0]
            user_principal_name = user["userPrincipalName"]
            client = get_graph_client()

            if operating_system.lower() == "all":
                filter_string = f"userPrincipalName eq '{user_principal_name}'"
            else:
                filter_string = (
                    f"userPrincipalName eq '{user_principal_name}' "
                    f"and operatingSystem eq '{operating_system}'"
                )

            query_params = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "deviceName", "operatingSystem", "osVersion", "model",
                    "manufacturer", "serialNumber", "enrolledDateTime", "lastSyncDateTime",
                    "complianceState", "managementState", "userPrincipalName", "userDisplayName",
                ],
                orderby=["deviceName"],
            )
            config = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            devices_response = await client.device_management.managed_devices.get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not devices_response or not devices_response.value:
                log_api_request(
                    operation="get_user_devices",
                    endpoint=endpoint,
                    parameters={
                        "user_search_term": user_search_term,
                        "upn": user_principal_name,
                        "os": operating_system,
                    },
                    response_summary=f"No {operating_system} devices found for {user['displayName']}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "user": user,
                    "devices": [],
                    "totalDevices": 0,
                    "message": f"No {operating_system} devices found for {user['displayName']} ({user_principal_name})",
                }

            devices = []
            for device in devices_response.value:
                devices.append({
                    "id": device.id,
                    "deviceName": device.device_name,
                    "operatingSystem": device.operating_system,
                    "osVersion": device.os_version,
                    "model": device.model,
                    "manufacturer": device.manufacturer,
                    "serialNumber": device.serial_number,
                    "enrolledDateTime": (
                        device.enrolled_date_time.isoformat() if device.enrolled_date_time else None
                    ),
                    "lastSyncDateTime": (
                        device.last_sync_date_time.isoformat() if device.last_sync_date_time else None
                    ),
                    "complianceState": (
                        device.compliance_state.value if device.compliance_state else None
                    ),
                    "managementState": (
                        device.management_state.value if device.management_state else None
                    ),
                    "userPrincipalName": device.user_principal_name,
                    "userDisplayName": device.user_display_name,
                })

            log_api_request(
                operation="get_user_devices",
                endpoint=endpoint,
                parameters={
                    "user_search_term": user_search_term,
                    "upn": user_principal_name,
                    "os": operating_system,
                },
                response_summary=f"Found {len(devices)} devices for {user['displayName']}",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "user": user,
                "devices": devices,
                "totalDevices": len(devices),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error getting user devices: {e}")
            log_api_request(
                operation="get_user_devices",
                endpoint=endpoint,
                parameters={"user_search_term": user_search_term, "os": operating_system},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
