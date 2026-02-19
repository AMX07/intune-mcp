"""Sign-in log analysis tools."""

import time
from datetime import datetime, timedelta, timezone
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request, search_users
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register sign-in log tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get Sign-In Logs")
    async def get_signin_logs(
        user_search_term: str,
        days_back: int = 7,
        successful_only: bool = True,
        max_results: int = 100,
    ) -> dict[str, Any]:
        """Retrieve sign-in logs to identify which devices a user has logged into.

        Searches for users matching the search term, then retrieves their sign-in history.
        If multiple users match, returns the list of matching users to choose from.

        IMPORTANT: Requires AuditLog.Read.All application permission and Microsoft Entra ID P1/P2 license.

        Args:
            user_search_term: Partial name or email to search for (e.g., "john", "john.doe")
            days_back: Number of days of sign-in history to retrieve, 1-30 (default: 7)
            successful_only: Only include successful sign-ins (default: True)
            max_results: Maximum number of sign-in records to return, 1-1000 (default: 100)
        """
        start_time = time.time()
        endpoint = "/auditLogs/signIns"

        try:
            logger.info(f"Searching for sign-in logs for user matching: {user_search_term}")

            users = await search_users(user_search_term, max_results=5)

            if not users:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_signin_logs",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    error=f"No users found matching: {user_search_term}",
                    duration_ms=duration_ms,
                )
                return {
                    "success": False,
                    "message": f"No users found matching '{user_search_term}'",
                    "users": [],
                    "signIns": [],
                }

            if len(users) > 1:
                duration_ms = (time.time() - start_time) * 1000
                log_api_request(
                    operation="get_signin_logs",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    response_summary=f"Multiple users found ({len(users)}), returning list",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "message": f"Multiple users found matching '{user_search_term}'. Please search with a more specific term.",
                    "matchingUsers": users,
                    "signIns": [],
                    "uniqueDevices": [],
                }

            user = users[0]
            user_id = user["id"]
            client = get_graph_client()

            start_date = datetime.now(timezone.utc) - timedelta(days=min(days_back, 30))
            start_date_str = start_date.strftime("%Y-%m-%dT%H:%M:%SZ")

            filter_parts = [
                f"userId eq '{user_id}'",
                f"createdDateTime ge {start_date_str}",
            ]
            if successful_only:
                filter_parts.append("status/errorCode eq 0")

            filter_string = " and ".join(filter_parts)

            from msgraph.generated.audit_logs.sign_ins.sign_ins_request_builder import (
                SignInsRequestBuilder,
            )

            query_params = SignInsRequestBuilder.SignInsRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "createdDateTime", "userPrincipalName", "userDisplayName",
                    "appDisplayName", "ipAddress", "clientAppUsed", "deviceDetail",
                    "location", "status",
                ],
                orderby=["createdDateTime desc"],
                top=min(max_results, 1000),
            )
            config = SignInsRequestBuilder.SignInsRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            signins_response = await client.audit_logs.sign_ins.get(request_configuration=config)
            duration_ms = (time.time() - start_time) * 1000

            if not signins_response or not signins_response.value:
                log_api_request(
                    operation="get_signin_logs",
                    endpoint=endpoint,
                    parameters={
                        "user_search_term": user_search_term,
                        "user_id": user_id,
                        "days_back": days_back,
                    },
                    response_summary=(
                        f"No sign-in logs found for {user['displayName']} "
                        f"in the last {days_back} days"
                    ),
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "user": user,
                    "signIns": [],
                    "totalSignIns": 0,
                    "uniqueDevices": [],
                    "message": (
                        f"No sign-in logs found for {user['displayName']} "
                        f"in the last {days_back} days"
                    ),
                }

            sign_ins = []
            device_map: dict[str, dict[str, Any]] = {}

            for signin in signins_response.value:
                device_detail = signin.device_detail
                device_info = {
                    "deviceId": device_detail.device_id if device_detail else None,
                    "displayName": device_detail.display_name if device_detail else None,
                    "operatingSystem": device_detail.operating_system if device_detail else None,
                    "browser": device_detail.browser if device_detail else None,
                    "isCompliant": device_detail.is_compliant if device_detail else None,
                    "isManaged": device_detail.is_managed if device_detail else None,
                }

                location = signin.location
                location_info = {
                    "city": location.city if location else None,
                    "state": location.state if location else None,
                    "countryOrRegion": location.country_or_region if location else None,
                }

                status = signin.status
                status_info = {
                    "errorCode": status.error_code if status else None,
                    "failureReason": status.failure_reason if status else None,
                }

                sign_ins.append({
                    "id": signin.id,
                    "createdDateTime": (
                        signin.created_date_time.isoformat() if signin.created_date_time else None
                    ),
                    "userPrincipalName": signin.user_principal_name,
                    "userDisplayName": signin.user_display_name,
                    "appDisplayName": signin.app_display_name,
                    "ipAddress": signin.ip_address,
                    "clientAppUsed": signin.client_app_used,
                    "deviceDetail": device_info,
                    "location": location_info,
                    "status": status_info,
                })

                if device_detail and device_detail.operating_system:
                    device_key = (
                        f"{device_detail.operating_system}|"
                        f"{device_detail.display_name or 'unknown'}|"
                        f"{device_detail.device_id or 'no-id'}"
                    )
                    if device_key not in device_map:
                        device_map[device_key] = {
                            "operatingSystem": device_detail.operating_system,
                            "deviceDisplayName": device_detail.display_name,
                            "deviceId": device_detail.device_id,
                            "lastSignIn": (
                                signin.created_date_time.isoformat()
                                if signin.created_date_time
                                else None
                            ),
                            "signInCount": 0,
                            "isManaged": device_detail.is_managed,
                            "isCompliant": device_detail.is_compliant,
                        }
                    device_map[device_key]["signInCount"] += 1

            unique_devices = sorted(
                device_map.values(), key=lambda x: x["signInCount"], reverse=True
            )

            log_api_request(
                operation="get_signin_logs",
                endpoint=endpoint,
                parameters={
                    "user_search_term": user_search_term,
                    "user_id": user_id,
                    "days_back": days_back,
                },
                response_summary=(
                    f"Found {len(sign_ins)} sign-ins across "
                    f"{len(unique_devices)} devices for {user['displayName']}"
                ),
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "user": user,
                "signIns": sign_ins,
                "totalSignIns": len(sign_ins),
                "uniqueDevices": unique_devices,
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            error_msg = str(e)

            if any(
                phrase in error_msg
                for phrase in (
                    "Authorization_RequestDenied",
                    "Insufficient privileges",
                    "Authentication_MSGraphPermissionMissing",
                )
            ):
                log_api_request(
                    operation="get_signin_logs",
                    endpoint=endpoint,
                    parameters={"user_search_term": user_search_term},
                    error="Access denied - missing AuditLog.Read.All permission",
                    duration_ms=duration_ms,
                )
                return {
                    "error": True,
                    "message": (
                        "Access denied. Sign-in logs require AuditLog.Read.All "
                        "application permission and a Microsoft Entra ID P1/P2 license."
                    ),
                }

            logger.error(f"Error getting sign-in logs: {e}")
            log_api_request(
                operation="get_signin_logs",
                endpoint=endpoint,
                parameters={"user_search_term": user_search_term},
                error=error_msg,
                duration_ms=duration_ms,
            )
            return {"error": True, "message": error_msg}
