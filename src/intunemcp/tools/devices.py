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

    @mcp.tool(annotations=READ_ONLY, title="Get Device by Name")
    async def get_device_by_name(
        device_name: str,
        max_results: int = 10,
    ) -> dict[str, Any]:
        """Look up Intune-managed device(s) by device name.

        Searches for devices whose name starts with the given search term.
        Returns detailed device information including management agent, encryption status,
        and registration state — useful for co-management and compliance investigations.

        Args:
            device_name: Full or partial device name to search for (e.g., "WINX1198", "PAW003")
            max_results: Maximum number of devices to return, 1-50 (default: 10)
        """
        from intunemcp.graph_client import get_graph_client

        start_time = time.time()
        endpoint = "/deviceManagement/managedDevices"

        try:
            logger.info(f"Searching for device by name: {device_name}")
            client = get_graph_client()

            filter_string = f"startswith(deviceName, '{device_name}')"

            query_params = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "deviceName", "operatingSystem", "osVersion", "model",
                    "manufacturer", "serialNumber", "enrolledDateTime", "lastSyncDateTime",
                    "complianceState", "managementState", "userPrincipalName", "userDisplayName",
                    "managementAgent", "deviceRegistrationState", "isEncrypted", "isSupervised",
                    "deviceEnrollmentType", "managedDeviceOwnerType",
                    "azureADDeviceId", "azureADRegistered",
                    "freeStorageSpaceInBytes", "totalStorageSpaceInBytes",
                    "wiFiMacAddress", "deviceCategoryDisplayName",
                ],
                orderby=["deviceName"],
                top=min(max_results, 50),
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
                    operation="get_device_by_name",
                    endpoint=endpoint,
                    parameters={"device_name": device_name},
                    response_summary=f"No devices found matching: {device_name}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "devices": [],
                    "totalDevices": 0,
                    "message": f"No devices found with name starting with '{device_name}'",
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
                    "managementAgent": (
                        device.management_agent.value if device.management_agent else None
                    ),
                    "deviceRegistrationState": (
                        device.device_registration_state.value if device.device_registration_state else None
                    ),
                    "isEncrypted": device.is_encrypted,
                    "isSupervised": device.is_supervised,
                    "deviceEnrollmentType": (
                        device.device_enrollment_type.value if device.device_enrollment_type else None
                    ),
                    "managedDeviceOwnerType": (
                        device.managed_device_owner_type.value if device.managed_device_owner_type else None
                    ),
                    "azureADDeviceId": device.azure_a_d_device_id,
                    "azureADRegistered": device.azure_a_d_registered,
                    "freeStorageSpaceInBytes": device.free_storage_space_in_bytes,
                    "totalStorageSpaceInBytes": device.total_storage_space_in_bytes,
                    "wiFiMacAddress": device.wi_fi_mac_address,
                    "deviceCategoryDisplayName": device.device_category_display_name,
                })

            log_api_request(
                operation="get_device_by_name",
                endpoint=endpoint,
                parameters={"device_name": device_name},
                response_summary=f"Found {len(devices)} devices matching '{device_name}'",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "devices": devices,
                "totalDevices": len(devices),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error searching device by name: {e}")
            log_api_request(
                operation="get_device_by_name",
                endpoint=endpoint,
                parameters={"device_name": device_name},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}

    @mcp.tool(annotations=READ_ONLY, title="Get Device Detected Apps")
    async def get_device_detected_apps(
        device_name: str = "",
        device_id: str = "",
        app_name: str = "",
        max_results: int = 50,
    ) -> dict[str, Any]:
        """List discovered/detected applications installed on a specific Intune-managed device.

        Looks up a device by name (or ID), then retrieves the list of applications
        detected on that device. This shows what is actually installed on the device,
        not just what Intune has deployed.

        Args:
            device_name: Device name to search for (e.g., "WINX1198"). Required if device_id is not provided.
            device_id: Intune device ID (skips name lookup). Required if device_name is not provided.
            app_name: Optional filter — only return apps whose name starts with this value (e.g., "RSAT", "Microsoft").
            max_results: Maximum number of apps to return, 1-200 (default: 50)
        """
        from msgraph.generated.device_management.detected_apps.detected_apps_request_builder import (
            DetectedAppsRequestBuilder,
        )

        from intunemcp.graph_client import get_graph_client

        start_time = time.time()
        endpoint = "/deviceManagement/managedDevices/{id}/detectedApps"

        try:
            if not device_name and not device_id:
                return {
                    "error": True,
                    "message": "Either device_name or device_id must be provided.",
                }

            client = get_graph_client()
            resolved_device_name = ""

            # Step 1: Resolve device name to device ID if needed
            if not device_id:
                logger.info(f"Resolving device name: {device_name}")
                filter_string = f"startswith(deviceName, '{device_name}')"
                query_params = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetQueryParameters(
                    filter=filter_string,
                    select=["id", "deviceName"],
                    top=5,
                )
                config = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetRequestConfiguration(
                    query_parameters=query_params
                )
                devices_response = await client.device_management.managed_devices.get(
                    request_configuration=config
                )

                if not devices_response or not devices_response.value:
                    duration_ms = (time.time() - start_time) * 1000
                    log_api_request(
                        operation="get_device_detected_apps",
                        endpoint=endpoint,
                        parameters={"device_name": device_name},
                        error=f"No devices found matching: {device_name}",
                        duration_ms=duration_ms,
                    )
                    return {
                        "success": False,
                        "message": f"No devices found with name starting with '{device_name}'",
                        "detectedApps": [],
                        "totalApps": 0,
                    }

                if len(devices_response.value) > 1:
                    duration_ms = (time.time() - start_time) * 1000
                    matching = [
                        {"id": d.id, "deviceName": d.device_name}
                        for d in devices_response.value
                    ]
                    log_api_request(
                        operation="get_device_detected_apps",
                        endpoint=endpoint,
                        parameters={"device_name": device_name},
                        response_summary=f"Multiple devices match ({len(matching)}), returning list",
                        duration_ms=duration_ms,
                    )
                    return {
                        "success": True,
                        "message": f"Multiple devices match '{device_name}'. Please use a more specific name or provide the device_id.",
                        "matchingDevices": matching,
                        "detectedApps": [],
                        "totalApps": 0,
                    }

                device_id = devices_response.value[0].id
                resolved_device_name = devices_response.value[0].device_name
            else:
                resolved_device_name = device_id  # Use ID as fallback display name

            # Step 2: Query detected apps for the device
            logger.info(f"Fetching detected apps for device: {resolved_device_name} ({device_id})")
            url = f"https://graph.microsoft.com/v1.0/deviceManagement/managedDevices/{device_id}/detectedApps"

            query_params = DetectedAppsRequestBuilder.DetectedAppsRequestBuilderGetQueryParameters(
                select=["id", "displayName", "version", "platform", "publisher", "sizeInByte", "deviceCount"],
                top=min(max_results, 200),
                orderby=["displayName"],
            )
            config = DetectedAppsRequestBuilder.DetectedAppsRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            apps_response = await client.device_management.detected_apps.with_url(url).get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not apps_response or not apps_response.value:
                log_api_request(
                    operation="get_device_detected_apps",
                    endpoint=endpoint,
                    parameters={"device_id": device_id, "device_name": resolved_device_name},
                    response_summary="No detected apps found",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "device": {"id": device_id, "deviceName": resolved_device_name},
                    "detectedApps": [],
                    "totalApps": 0,
                    "message": f"No detected apps found on device '{resolved_device_name}'",
                }

            apps = []
            for app in apps_response.value:
                # Client-side name filter (server-side may not be supported on this endpoint)
                if app_name and not (app.display_name or "").lower().startswith(app_name.lower()):
                    continue
                apps.append({
                    "id": app.id,
                    "displayName": app.display_name,
                    "version": app.version,
                    "platform": app.platform.value if app.platform else None,
                    "publisher": app.publisher,
                    "sizeInByte": app.size_in_byte,
                    "deviceCount": app.device_count,
                })

            log_api_request(
                operation="get_device_detected_apps",
                endpoint=endpoint,
                parameters={
                    "device_id": device_id,
                    "device_name": resolved_device_name,
                    "app_name": app_name,
                },
                response_summary=f"Found {len(apps)} detected apps on {resolved_device_name}",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "device": {"id": device_id, "deviceName": resolved_device_name},
                "detectedApps": apps,
                "totalApps": len(apps),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error fetching detected apps: {e}")
            log_api_request(
                operation="get_device_detected_apps",
                endpoint=endpoint,
                parameters={"device_name": device_name, "device_id": device_id},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
