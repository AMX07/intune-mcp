# Intune MCP Server

A read-only [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server for Microsoft Intune and Entra ID. Exposes user profiles, device inventory, group memberships, sign-in logs, compliance policies, device configurations, conditional access policies, and managed apps from Microsoft Graph API as MCP tools, resources, and prompts.

All operations are **read-only** — no data is modified in your tenant.

## Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (package manager)
- An Azure AD app registration with the required Microsoft Graph permissions (see [Permissions](#permissions))
- For sign-in logs: Microsoft Entra ID P1 or P2 license

## Quick Start

### 1. Clone and install

```bash
git clone git@bitbucket.org:indianafarmbureau/intune-mcp.git
cd intune-mcp
uv sync
```

### 2. Configure environment

Create a `.env` file in the project root:

```env
AZURE_CLIENT_ID=<your-app-client-id>
AZURE_TENANT_ID=<your-tenant-id>
AZURE_CLIENT_SECRET=<your-client-secret>
LOG_FILE_PATH=./api_requests.log    # optional, defaults to ./api_requests.log
```

### 3. Run the server

```bash
uv run intunemcp
```

The server uses STDIO transport and is designed to be launched by an MCP client (Claude Desktop, MCP Inspector, etc.).

## Claude Desktop Configuration

Add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "intune": {
      "command": "uv",
      "args": [
        "--directory", "/path/to/intune-mcp",
        "run", "intunemcp"
      ]
    }
  }
}
```

## MCP Inspector

Test the server with the MCP Inspector:

```bash
npx @modelcontextprotocol/inspector uv run intunemcp
```

## Permissions

The server uses application permissions (client credentials flow). Register an app in Azure Portal and grant admin consent for the following:

| Permission | Type | Purpose |
|---|---|---|
| `User.Read.All` | Application | Search and read user profiles |
| `DeviceManagementManagedDevices.Read.All` | Application | Read Intune device inventory and compliance |
| `Directory.Read.All` | Application | Read group memberships and directory objects |
| `AuditLog.Read.All` | Application | Read sign-in logs (requires P1/P2 license) |
| `DeviceManagementConfiguration.Read.All` | Application | Read compliance policies and device configurations |
| `Policy.Read.All` | Application | Read conditional access policies |
| `DeviceManagementApps.Read.All` | Application | Read managed application inventory |

### Azure App Registration Steps

1. Go to **Azure Portal** > **App registrations** > **New registration**
2. Name: `intune-mcp` (or your preference)
3. Supported account types: **Single tenant**
4. Go to **API permissions** > **Add a permission** > **Microsoft Graph** > **Application permissions**
5. Add the seven permissions listed above
6. Click **Grant admin consent**
7. Go to **Certificates & secrets** > **New client secret** and save the value to your `.env`

## Tools

All tools are annotated as read-only, non-destructive, and idempotent.

### get_user_profile

Search for users by display name, email, or UPN (partial match).

| Parameter | Type | Default | Description |
|---|---|---|---|
| `search_term` | string | required | Partial name, email, or UPN (e.g., "john", "john.doe") |

### get_user_devices

Find Intune-managed devices for a user. If multiple users match, returns the list to narrow down.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `user_search_term` | string | required | Partial name or email |
| `operating_system` | string | `"Windows"` | Filter: "Windows", "iOS", "Android", "macOS", or "all" |

### get_group_members

List user members of an Entra ID group by searching its name.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `group_search_term` | string | required | Partial group name (e.g., "engineering") |
| `max_members` | int | `100` | Maximum members to return (1-999) |

### get_signin_logs

Retrieve sign-in history for a user, including device and location details. Requires `AuditLog.Read.All`.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `user_search_term` | string | required | Partial name or email |
| `days_back` | int | `7` | Days of history (1-30) |
| `successful_only` | bool | `true` | Only include successful sign-ins |
| `max_results` | int | `100` | Maximum records (1-1000) |

### get_user_group_memberships

List all Entra ID groups a user belongs to (inverse of get_group_members).

| Parameter | Type | Default | Description |
|---|---|---|---|
| `user_search_term` | string | required | Partial name or email |

### get_compliance_policies

List Intune device compliance policies. These define rules devices must meet (minimum OS version, encryption, password complexity, etc.).

| Parameter | Type | Default | Description |
|---|---|---|---|
| `policy_name` | string | `""` | Optional partial name filter (e.g., "Windows", "iOS"). Empty for all. |
| `max_results` | int | `50` | Maximum policies to return (1-200) |

### get_device_configurations

List Intune device configuration profiles. These push settings to devices (Wi-Fi, VPN, email, restrictions, etc.).

| Parameter | Type | Default | Description |
|---|---|---|---|
| `config_name` | string | `""` | Optional partial name filter (e.g., "Wi-Fi", "VPN"). Empty for all. |
| `max_results` | int | `50` | Maximum configurations to return (1-200) |

### get_conditional_access_policies

List Entra ID conditional access policies. These control how and when users can access cloud apps (require MFA, block risky sign-ins, require compliant devices, etc.).

| Parameter | Type | Default | Description |
|---|---|---|---|
| `policy_name` | string | `""` | Optional partial name filter (e.g., "MFA", "Block"). Empty for all. |
| `max_results` | int | `50` | Maximum policies to return (1-200) |

### get_managed_apps

List Intune-managed applications, including type (iOS store app, Windows MSI, web app), publisher, and publishing state.

| Parameter | Type | Default | Description |
|---|---|---|---|
| `app_name` | string | `""` | Optional partial name filter (e.g., "Teams", "Outlook"). Empty for all. |
| `max_results` | int | `50` | Maximum apps to return (1-200) |

## Resources

Resources are passive data sources accessible without tool invocation.

| URI | Description |
|---|---|
| `intune://permissions/required` | Lists all required and optional Graph API permissions with purposes |
| `intune://server/capabilities` | Describes all available tools, resources, and prompts |

## Prompts

Prompts are workflow templates that guide multi-step investigations. Select them from your MCP client's prompt picker.

### investigate_device_compliance

Guides through a device compliance investigation: find device, check compliance state, review sync timing, check the user's other devices, and summarize findings.

| Argument | Description |
|---|---|
| `device_name` | Name or partial name of the device |

### audit_user_access

Comprehensive user access audit: profile lookup, group memberships, device inventory, sign-in activity (including failures), anomaly detection, and risk assessment.

| Argument | Description |
|---|---|
| `user_name` | Name or partial name of the user |
| `days_back` | Days of sign-in history to review (default: "7") |

### investigate_signin_anomalies

30-day sign-in anomaly investigation: collect all sign-ins (including failures), cross-reference with known devices, identify geographic anomalies / impossible travel / unknown devices / failed attempt clusters, and produce a risk assessment.

| Argument | Description |
|---|---|
| `user_name` | Name or partial name of the user |

## Project Structure

```
intune-mcp/
├── pyproject.toml
├── src/
│   └── intunemcp/
│       ├── __init__.py
│       ├── server.py           # FastMCP init, registers all components, main()
│       ├── config.py           # Env loading, logging, Azure credential validation
│       ├── graph_client.py     # GraphServiceClient singleton
│       ├── helpers/
│       │   ├── search.py       # search_users(), search_groups()
│       │   ├── serializers.py  # serialize_user()
│       │   └── api_logger.py   # log_api_request(), rotating file handler
│       ├── tools/
│       │   ├── users.py        # get_user_profile, get_user_group_memberships
│       │   ├── devices.py      # get_user_devices
│       │   ├── groups.py       # get_group_members
│       │   ├── signin.py       # get_signin_logs
│       │   ├── compliance.py   # get_compliance_policies, get_device_configurations
│       │   ├── policies.py     # get_conditional_access_policies
│       │   └── apps.py         # get_managed_apps
│       ├── resources/
│       │   └── info.py         # permissions, server capabilities
│       └── prompts/
│           └── workflows.py    # investigation & audit prompts
└── .env                        # not committed — Azure credentials
```

## API Request Logging

All Graph API calls are logged to a rotating log file (`api_requests.log` by default). Each entry includes:

- Timestamp (UTC)
- Operation name and endpoint
- Request parameters
- Response summary or error
- Duration in milliseconds

The log file rotates at 5 MB with 3 backups retained. Override the path with the `LOG_FILE_PATH` environment variable.
