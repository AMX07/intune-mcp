"""MCP workflow prompts for investigation and audit scenarios."""

from mcp.server.fastmcp.prompts import base


def register(mcp) -> None:
    """Register workflow prompts on the MCP server."""

    @mcp.prompt()
    def investigate_device_compliance(device_name: str) -> list[base.Message]:
        """Step-by-step workflow to investigate a device's compliance status.

        Guides through: find the device -> check compliance state -> review sync
        timing -> summarize findings with remediation suggestions.

        Args:
            device_name: The name (or partial name) of the device to investigate
        """
        return [
            base.UserMessage(
                f"""Investigate the compliance status of device "{device_name}" using the following steps:

1. **Find the device**: Use get_device_by_name with the device name to locate the device
   directly. This returns device details, assigned user, management agent, encryption status,
   and registration state. If multiple devices match, ask me to narrow down.

2. **Review device details**: From the device results, examine:
   - complianceState (compliant, noncompliant, unknown, etc.)
   - lastSyncDateTime (is it recent or stale?)
   - operatingSystem and osVersion (is the OS up to date?)
   - managementState and managementAgent (is it properly managed? co-managed?)
   - isEncrypted (is BitLocker/FileVault enabled?)

3. **Check the user's other devices**: Look at all devices for the same user
   (use get_user_devices with operating_system="all") to see if this is an isolated issue or a pattern.

4. **Check installed applications** (optional): If software compliance is a concern,
   use get_device_detected_apps to see what applications are installed on the device.

5. **Summarize findings**: Provide a clear summary including:
   - Current compliance state and what it means
   - How recently the device synced with Intune
   - Whether the OS version appears current
   - Management agent and encryption status
   - Any concerns or recommended actions
   - Whether other devices for this user show similar issues"""
            )
        ]

    @mcp.prompt()
    def audit_user_access(
        user_name: str,
        days_back: str = "7",
    ) -> list[base.Message]:
        """Comprehensive audit of a user's access, devices, and activity.

        Guides through: user profile -> group memberships -> devices -> sign-in
        logs -> anomaly summary.

        Args:
            user_name: The name (or partial name) of the user to audit
            days_back: Number of days of sign-in history to review (default: "7")
        """
        return [
            base.UserMessage(
                f"""Perform a comprehensive access audit for user "{user_name}" covering the last {days_back} days.
Follow these steps in order:

1. **User Profile**: Use get_user_profile to find the user and confirm their identity.
   Note their department, job title, and office location.

2. **Group Memberships**: Use get_user_group_memberships to list all groups the user belongs to.
   Flag any groups that seem unusual for their role/department.

3. **Device Inventory**: Use get_user_devices with operating_system="all" to see every
   device registered to this user. For each device note:
   - Compliance status
   - Last sync time
   - OS version

4. **Sign-In Activity**: Use get_signin_logs with days_back={days_back} and
   successful_only=false to see both successful and failed sign-ins. Look for:
   - Unusual locations or IP addresses
   - Failed sign-in attempts (potential brute force)
   - Sign-ins from unmanaged or non-compliant devices
   - Off-hours activity

5. **Audit Summary**: Compile a report with:
   - User overview (name, role, department)
   - Total groups and any notable memberships
   - Device count and compliance overview
   - Sign-in patterns and any anomalies detected
   - Risk assessment (low/medium/high) with reasoning
   - Recommended follow-up actions if any"""
            )
        ]

    @mcp.prompt()
    def investigate_signin_anomalies(user_name: str) -> list[base.Message]:
        """Investigate potential sign-in anomalies for a user.

        Guides through: 30-day sign-in history (including failures) -> cross-reference
        with known devices -> risk assessment.

        Args:
            user_name: The name (or partial name) of the user to investigate
        """
        return [
            base.UserMessage(
                f"""Investigate sign-in anomalies for user "{user_name}" using a 30-day lookback.
Follow these steps:

1. **Identify the user**: Use get_user_profile to confirm the user's identity.

2. **Get all sign-ins (including failures)**: Use get_signin_logs with days_back=30,
   successful_only=false, and max_results=500 to get a comprehensive view.

3. **Get known devices**: Use get_user_devices with operating_system="all" to establish
   the user's baseline device inventory.

4. **Analyze sign-in patterns**: Review the sign-in data for:
   - **Geographic anomalies**: Sign-ins from unusual or multiple countries/regions
   - **Impossible travel**: Sign-ins from distant locations within short time periods
   - **Unknown devices**: Sign-ins from devices not in the user's Intune inventory
   - **Failed attempts**: Clusters of failed sign-ins (potential credential attacks)
   - **Unusual apps**: Sign-ins to apps the user doesn't typically access
   - **Non-compliant devices**: Sign-ins from devices marked as non-compliant
   - **Off-hours patterns**: Activity during unusual hours for the user's location

5. **Risk Assessment**: Provide a structured assessment:
   - Overall risk level (Low / Medium / High / Critical)
   - Specific anomalies found with evidence
   - Timeline of suspicious events
   - Recommended immediate actions (if any)
   - Suggested longer-term security measures"""
            )
        ]
