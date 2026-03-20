"""Static MCP resources for server information and permissions."""

import json


def register(mcp) -> None:
    """Register informational resources on the MCP server."""

    @mcp.resource("intune://permissions/required")
    def get_required_permissions() -> str:
        """List all required Microsoft Graph API permissions and their purposes.

        Useful for initial setup and troubleshooting access issues.
        """
        permissions = {
            "required": [
                {
                    "permission": "User.Read.All",
                    "type": "Application",
                    "purpose": "Search and read user profiles from Entra ID",
                    "usedBy": ["get_user_profile", "get_user_group_memberships"],
                },
                {
                    "permission": "DeviceManagementManagedDevices.Read.All",
                    "type": "Application",
                    "purpose": "Read Intune-managed device inventory and compliance state",
                    "usedBy": ["get_user_devices", "get_device_by_name", "get_device_detected_apps"],
                },
                {
                    "permission": "Directory.Read.All",
                    "type": "Application",
                    "purpose": "Read group memberships and directory objects",
                    "usedBy": [
                        "get_group_members",
                        "get_user_group_memberships",
                    ],
                },
                {
                    "permission": "AuditLog.Read.All",
                    "type": "Application",
                    "purpose": "Read sign-in logs (requires Entra ID P1/P2 license)",
                    "usedBy": ["get_signin_logs"],
                },
                {
                    "permission": "DeviceManagementConfiguration.Read.All",
                    "type": "Application",
                    "purpose": "Read compliance policies and device configurations",
                    "usedBy": ["get_compliance_policies", "get_device_configurations"],
                },
                {
                    "permission": "Policy.Read.All",
                    "type": "Application",
                    "purpose": "Read conditional access policies",
                    "usedBy": ["get_conditional_access_policies"],
                },
                {
                    "permission": "DeviceManagementApps.Read.All",
                    "type": "Application",
                    "purpose": "Read managed application inventory",
                    "usedBy": ["get_managed_apps"],
                },
            ],
            "notes": [
                "All permissions use the Application (client credentials) flow",
                "Permissions must be granted admin consent in Azure Portal",
                "AuditLog.Read.All additionally requires Entra ID P1 or P2 licensing",
            ],
        }
        return json.dumps(permissions, indent=2)

    @mcp.resource("intune://server/capabilities")
    def get_server_capabilities() -> str:
        """Describe all available tools and what they can do.

        Provides a high-level overview of the server's capabilities for discovery.
        """
        capabilities = {
            "server": "intune",
            "version": "0.2.0",
            "mode": "read-only",
            "tools": [
                {
                    "name": "get_user_profile",
                    "description": "Search Entra ID users by name, email, or UPN",
                    "inputs": ["search_term"],
                    "returns": "User profile details (name, email, job title, department)",
                },
                {
                    "name": "get_user_devices",
                    "description": "List Intune-managed devices for a user",
                    "inputs": ["user_search_term", "operating_system"],
                    "returns": "Device inventory with compliance and sync status",
                },
                {
                    "name": "get_device_by_name",
                    "description": "Look up Intune-managed devices by device name",
                    "inputs": ["device_name", "max_results"],
                    "returns": "Device details with management agent, encryption, and registration state",
                },
                {
                    "name": "get_device_detected_apps",
                    "description": "List detected/discovered apps installed on a specific device",
                    "inputs": ["device_name", "device_id", "app_name", "max_results"],
                    "returns": "Detected app list with version, platform, publisher, and size",
                },
                {
                    "name": "get_group_members",
                    "description": "List members of an Entra ID group",
                    "inputs": ["group_search_term", "max_members"],
                    "returns": "Group member list with profile details",
                },
                {
                    "name": "get_signin_logs",
                    "description": "Retrieve user sign-in history and device usage",
                    "inputs": [
                        "user_search_term",
                        "days_back",
                        "successful_only",
                        "max_results",
                    ],
                    "returns": "Sign-in records with device, location, and status details",
                },
                {
                    "name": "get_user_group_memberships",
                    "description": "List all groups a user belongs to",
                    "inputs": ["user_search_term"],
                    "returns": "Group membership list with group details",
                },
                {
                    "name": "get_compliance_policies",
                    "description": "List Intune device compliance policies",
                    "inputs": ["policy_name", "max_results"],
                    "returns": "Compliance policy list with type, version, and timestamps",
                },
                {
                    "name": "get_device_configurations",
                    "description": "List Intune device configuration profiles",
                    "inputs": ["config_name", "max_results"],
                    "returns": "Configuration profile list with type, version, and timestamps",
                },
                {
                    "name": "get_conditional_access_policies",
                    "description": "List Entra ID conditional access policies",
                    "inputs": ["policy_name", "max_results"],
                    "returns": "Conditional access policies with conditions and grant controls",
                },
                {
                    "name": "get_managed_apps",
                    "description": "List Intune-managed applications",
                    "inputs": ["app_name", "max_results"],
                    "returns": "Managed app list with publisher, type, and publishing state",
                },
            ],
            "resources": [
                {
                    "uri": "intune://permissions/required",
                    "description": "Required Graph API permissions and their purposes",
                },
                {
                    "uri": "intune://server/capabilities",
                    "description": "This resource - server capability overview",
                },
            ],
            "prompts": [
                {
                    "name": "investigate_device_compliance",
                    "description": "Step-by-step device compliance investigation workflow",
                },
                {
                    "name": "audit_user_access",
                    "description": "Comprehensive user access and activity audit workflow",
                },
                {
                    "name": "investigate_signin_anomalies",
                    "description": "Sign-in anomaly detection and risk assessment workflow",
                },
            ],
        }
        return json.dumps(capabilities, indent=2)
