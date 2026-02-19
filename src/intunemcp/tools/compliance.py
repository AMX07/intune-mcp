"""Compliance policy and device configuration tools."""

import time
from typing import Any

from intunemcp.config import logger
from intunemcp.graph_client import get_graph_client
from intunemcp.helpers import log_api_request
from intunemcp.tools import READ_ONLY


def register(mcp) -> None:
    """Register compliance and configuration tools on the MCP server."""

    @mcp.tool(annotations=READ_ONLY, title="Get Compliance Policies")
    async def get_compliance_policies(
        policy_name: str = "",
        max_results: int = 50,
    ) -> dict[str, Any]:
        """List Intune device compliance policies, optionally filtered by name.

        Returns compliance policies that define what rules devices must meet
        (e.g., minimum OS version, encryption required, password complexity).

        Args:
            policy_name: Optional partial name filter (e.g., "Windows", "iOS"). Leave empty for all policies.
            max_results: Maximum number of policies to return, 1-200 (default: 50)
        """
        from msgraph.generated.device_management.device_compliance_policies.device_compliance_policies_request_builder import (
            DeviceCompliancePoliciesRequestBuilder,
        )

        start_time = time.time()
        endpoint = "/deviceManagement/deviceCompliancePolicies"

        try:
            logger.info(f"Fetching compliance policies (filter: '{policy_name}')")
            client = get_graph_client()

            filter_string = (
                f"startswith(displayName, '{policy_name}')" if policy_name else None
            )

            query_params = DeviceCompliancePoliciesRequestBuilder.DeviceCompliancePoliciesRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "displayName", "description", "createdDateTime",
                    "lastModifiedDateTime", "version",
                ],
                top=min(max_results, 200),
                orderby=["displayName"],
            )
            config = DeviceCompliancePoliciesRequestBuilder.DeviceCompliancePoliciesRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            response = await client.device_management.device_compliance_policies.get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not response or not response.value:
                log_api_request(
                    operation="get_compliance_policies",
                    endpoint=endpoint,
                    parameters={"policy_name": policy_name},
                    response_summary="No compliance policies found",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "policies": [],
                    "totalCount": 0,
                    "message": f"No compliance policies found{f' matching {policy_name!r}' if policy_name else ''}",
                }

            policies = []
            for policy in response.value:
                policies.append({
                    "id": policy.id,
                    "displayName": policy.display_name,
                    "description": policy.description,
                    "policyType": policy.odata_type,
                    "createdDateTime": (
                        policy.created_date_time.isoformat() if policy.created_date_time else None
                    ),
                    "lastModifiedDateTime": (
                        policy.last_modified_date_time.isoformat()
                        if policy.last_modified_date_time
                        else None
                    ),
                    "version": policy.version,
                })

            log_api_request(
                operation="get_compliance_policies",
                endpoint=endpoint,
                parameters={"policy_name": policy_name},
                response_summary=f"Found {len(policies)} compliance policies",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "policies": policies,
                "totalCount": len(policies),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error fetching compliance policies: {e}")
            log_api_request(
                operation="get_compliance_policies",
                endpoint=endpoint,
                parameters={"policy_name": policy_name},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}

    @mcp.tool(annotations=READ_ONLY, title="Get Device Configurations")
    async def get_device_configurations(
        config_name: str = "",
        max_results: int = 50,
    ) -> dict[str, Any]:
        """List Intune device configuration profiles, optionally filtered by name.

        Returns configuration profiles that push settings to devices
        (e.g., Wi-Fi profiles, VPN configs, email settings, restrictions).

        Args:
            config_name: Optional partial name filter (e.g., "Wi-Fi", "VPN"). Leave empty for all configurations.
            max_results: Maximum number of configurations to return, 1-200 (default: 50)
        """
        from msgraph.generated.device_management.device_configurations.device_configurations_request_builder import (
            DeviceConfigurationsRequestBuilder,
        )

        start_time = time.time()
        endpoint = "/deviceManagement/deviceConfigurations"

        try:
            logger.info(f"Fetching device configurations (filter: '{config_name}')")
            client = get_graph_client()

            filter_string = (
                f"startswith(displayName, '{config_name}')" if config_name else None
            )

            query_params = DeviceConfigurationsRequestBuilder.DeviceConfigurationsRequestBuilderGetQueryParameters(
                filter=filter_string,
                select=[
                    "id", "displayName", "description", "createdDateTime",
                    "lastModifiedDateTime", "version",
                ],
                top=min(max_results, 200),
                orderby=["displayName"],
            )
            config = DeviceConfigurationsRequestBuilder.DeviceConfigurationsRequestBuilderGetRequestConfiguration(
                query_parameters=query_params
            )

            response = await client.device_management.device_configurations.get(
                request_configuration=config
            )
            duration_ms = (time.time() - start_time) * 1000

            if not response or not response.value:
                log_api_request(
                    operation="get_device_configurations",
                    endpoint=endpoint,
                    parameters={"config_name": config_name},
                    response_summary="No device configurations found",
                    duration_ms=duration_ms,
                )
                return {
                    "success": True,
                    "configurations": [],
                    "totalCount": 0,
                    "message": f"No device configurations found{f' matching {config_name!r}' if config_name else ''}",
                }

            configurations = []
            for cfg in response.value:
                configurations.append({
                    "id": cfg.id,
                    "displayName": cfg.display_name,
                    "description": cfg.description,
                    "configurationType": cfg.odata_type,
                    "createdDateTime": (
                        cfg.created_date_time.isoformat() if cfg.created_date_time else None
                    ),
                    "lastModifiedDateTime": (
                        cfg.last_modified_date_time.isoformat()
                        if cfg.last_modified_date_time
                        else None
                    ),
                    "version": cfg.version,
                })

            log_api_request(
                operation="get_device_configurations",
                endpoint=endpoint,
                parameters={"config_name": config_name},
                response_summary=f"Found {len(configurations)} device configurations",
                duration_ms=duration_ms,
            )

            return {
                "success": True,
                "configurations": configurations,
                "totalCount": len(configurations),
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error(f"Error fetching device configurations: {e}")
            log_api_request(
                operation="get_device_configurations",
                endpoint=endpoint,
                parameters={"config_name": config_name},
                error=str(e),
                duration_ms=duration_ms,
            )
            return {"error": True, "message": str(e)}
