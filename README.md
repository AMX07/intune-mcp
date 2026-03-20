# Intune MCP Server

A read-only [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server for Microsoft Intune and Entra ID, built on the **Microsoft Graph SDK** — the same fluent API surface used by the [.NET Microsoft Graph SDK](https://learn.microsoft.com/en-us/graph/sdks/sdks-overview). Exposes user profiles, device inventory, group memberships, sign-in logs, compliance policies, device configurations, conditional access policies, and managed apps as MCP tools, resources, and prompts.

All operations are **read-only** — no data is modified in your tenant.

## Microsoft Graph API Integration

This project is a practical demonstration of building on the Microsoft Graph platform — the unified API behind Microsoft 365, Intune, and Entra ID. The Python `msgraph-sdk` used here shares the same Kiota-generated, fluent request-builder pattern as the .NET `Microsoft.Graph` SDK, so the query construction, OData filtering, and response handling translate directly between languages.

### Graph SDK Fluent API

Every tool in this server exercises the Graph SDK's fluent builder chain — the same pattern used in .NET's `GraphServiceClient`:

```python
# Python (this project)
result = await client.device_management.managed_devices.get(request_configuration=config)

# Equivalent .NET
var result = await client.DeviceManagement.ManagedDevices.GetAsync(config);
```

Request configuration follows the builder pattern for query parameters (`$filter`, `$select`, `$top`, `$orderby`):

```python
query_params = ManagedDevicesRequestBuilder.ManagedDevicesRequestBuilderGetQueryParameters(
    filter="startswith(deviceName, 'WINX')",
    select=["id", "deviceName", "operatingSystem", "complianceState", ...],
    top=10,
    orderby=["deviceName"],
)
config = RequestConfiguration(query_parameters=query_params)
```

### OData Query Patterns

The server constructs OData queries across every major Graph endpoint:

| Pattern | Example | Used In |
|---------|---------|---------|
| `$filter` with `startswith()` | `startswith(displayName, 'john')` | User search, device lookup, group search |
| `$filter` with `eq` | `operatingSystem eq 'Windows'` | Device filtering by OS |
| `$filter` with date ranges | `createdDateTime ge 2025-03-01T00:00:00Z` | Sign-in log queries |
| `$filter` compound expressions | `userPrincipalName eq '...' and status/errorCode eq 0` | Sign-in logs with status filter |
| `$select` | 18+ field projections per endpoint | All tools — reduces payload size |
| `$top` / `$orderby` | `top=50, orderby=["createdDateTime desc"]` | Pagination and sorting |
| `$expand` | Nested object expansion | Conditional access policy conditions |

### Client Credentials Flow (Application Permissions)

Authentication uses the `ClientSecretCredential` from `azure-identity` — the same MSAL-backed credential class available in .NET's `Azure.Identity`:

```python
credential = ClientSecretCredential(
    tenant_id=AZURE_TENANT_ID,
    client_id=AZURE_CLIENT_ID,
    client_secret=AZURE_CLIENT_SECRET,
)
client = GraphServiceClient(credentials=credential, scopes=["https://graph.microsoft.com/.default"])
```

The Graph client is managed as a singleton to reuse token caches and HTTP connections across requests.

### Graph Endpoints Covered

| Endpoint | Operations |
|----------|-----------|
| `/users` | Search by displayName, UPN, or mail with OData `$filter` |
| `/users/{id}/memberOf` | Enumerate group memberships, filter by `#microsoft.graph.group` OData type |
| `/deviceManagement/managedDevices` | Inventory with OS filter, compliance state, encryption status, management agent |
| `/deviceManagement/managedDevices/{id}/detectedApps` | Discovered software on a specific device |
| `/groups` and `/groups/{id}/members` | Group search and member enumeration with pagination |
| `/auditLogs/signIns` | Sign-in history with date range, status, and user filters |
| `/deviceManagement/deviceCompliancePolicies` | Compliance rules (OS version, encryption, password complexity) |
| `/deviceManagement/deviceConfigurations` | Configuration profiles (Wi-Fi, VPN, email, restrictions) |
| `/identity/conditionalAccess/policies` | Conditional access rules (MFA, device compliance, risk-based) |
| `/deviceAppManagement/mobileApps` | Managed app inventory (iOS store, Win32, MSI, web apps) |

### Error Handling and Observability

- Graph API errors are classified (authorization failures vs. transient errors) with specific guidance on missing permissions
- Every API call is timed and logged with operation name, endpoint, parameters, and duration via a rotating file logger
- Null-safe response handling throughout — Graph responses with missing fields never cause crashes

## Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (package manager)
- An Azure AD app registration with the required Microsoft Graph permissions (see [Permissions](#permissions))
- For sign-in logs: Microsoft Entra ID P1 or P2 license

## Quick Start

### 1. Clone and install

```bash
git clone <repo-url>
cd intune-mcp
uv sync
```

### 2. Configure environment

Create a `.env` file in the project root:

```env
AZURE_CLIENT_ID=<your-app-client-id>
AZURE_TENANT_ID=<your-tenant-id>
AZURE_CLIENT_SECRET=<your-client-secret>
LOG_FILE_PATH=./api_requests.log    # optional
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

The server uses **application permissions** (client credentials flow). Register an app in Azure Portal and grant admin consent for:

| Permission | Type | Purpose |
|---|---|---|
| `User.Read.All` | Application | Search and read user profiles |
| `DeviceManagementManagedDevices.Read.All` | Application | Read Intune device inventory, compliance, and detected apps |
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

| Tool | Description | Key Parameters |
|------|-------------|----------------|
| `get_user_profile` | Search users by display name, email, or UPN | `search_term` |
| `get_user_devices` | Find Intune-managed devices for a user | `user_search_term`, `operating_system` |
| `get_device_by_name` | Look up devices by name with extended details | `device_name`, `max_results` |
| `get_device_detected_apps` | List discovered apps installed on a device | `device_name` or `device_id`, `app_name` |
| `get_group_members` | List members of an Entra ID group | `group_search_term`, `max_members` |
| `get_signin_logs` | Retrieve sign-in history with device/location details | `user_search_term`, `days_back` |
| `get_user_group_memberships` | List all groups a user belongs to | `user_search_term` |
| `get_compliance_policies` | List device compliance policies | `policy_name` |
| `get_device_configurations` | List device configuration profiles | `config_name` |
| `get_conditional_access_policies` | List conditional access policies | `policy_name` |
| `get_managed_apps` | List managed applications | `app_name` |

## Resources

| URI | Description |
|---|---|
| `intune://permissions/required` | Lists all required and optional Graph API permissions with purposes |
| `intune://server/capabilities` | Describes all available tools, resources, and prompts |

## Prompts

Workflow templates that guide multi-step investigations:

| Prompt | Description |
|--------|-------------|
| `investigate_device_compliance` | Device compliance investigation: find device, check compliance state, review sync timing, check user's other devices |
| `audit_user_access` | Comprehensive user access audit: profile, group memberships, devices, sign-in activity, anomaly detection |
| `investigate_signin_anomalies` | 30-day sign-in anomaly investigation: geographic anomalies, impossible travel, unknown devices, failed attempt clusters |

## Architecture

```
intune-mcp/
├── pyproject.toml
├── src/
│   └── intunemcp/
│       ├── server.py           # FastMCP init, registers all components
│       ├── config.py           # Env loading, Azure credential validation
│       ├── graph_client.py     # GraphServiceClient singleton (ClientSecretCredential)
│       ├── helpers/
│       │   ├── search.py       # Reusable Graph search helpers (users, groups)
│       │   ├── serializers.py  # Response serialization
│       │   └── api_logger.py   # Rotating file logger for Graph API calls
│       ├── tools/              # One module per Graph domain
│       │   ├── users.py        # /users endpoint
│       │   ├── devices.py      # /deviceManagement/managedDevices
│       │   ├── groups.py       # /groups and /groups/{id}/members
│       │   ├── signin.py       # /auditLogs/signIns
│       │   ├── compliance.py   # /deviceManagement/deviceCompliancePolicies + deviceConfigurations
│       │   ├── policies.py     # /identity/conditionalAccess/policies
│       │   └── apps.py         # /deviceAppManagement/mobileApps
│       ├── resources/
│       │   └── info.py         # MCP resources (permissions, capabilities)
│       └── prompts/
│           └── workflows.py    # MCP workflow prompts
└── .env                        # Not committed — Azure credentials
```

## Dependencies

| Package | Purpose |
|---------|---------|
| `msgraph-sdk` >=1.53.0 | Microsoft Graph Python SDK (Kiota-generated, same API surface as .NET SDK) |
| `azure-identity` >=1.25.1 | Azure authentication (MSAL-backed, mirrors .NET `Azure.Identity`) |
| `mcp[cli]` >=1.26.0 | Model Context Protocol server framework |
| `httpx` >=0.28.1 | Async HTTP transport |
| `python-dotenv` >=1.2.1 | Environment configuration |
