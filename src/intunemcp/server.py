"""Intune MCP Server - Entry point and FastMCP initialization."""

import os

from mcp.server.fastmcp import FastMCP

from intunemcp.config import logger, validate_azure_config

mcp = FastMCP(
    "intune",
    instructions=(
        "Read-only MCP server for Microsoft Intune and Entra ID. "
        "Provides user search, device lookup by name, device inventory, "
        "detected/installed app discovery, group membership, sign-in logs, "
        "and compliance data via Microsoft Graph API. All operations are read-only."
    ),
)

# Register all tools, resources, and prompts
from intunemcp.tools import users, devices, groups, signin, compliance, policies, apps  # noqa: E402
from intunemcp.resources import info  # noqa: E402
from intunemcp.prompts import workflows  # noqa: E402

users.register(mcp)
devices.register(mcp)
groups.register(mcp)
signin.register(mcp)
compliance.register(mcp)
policies.register(mcp)
apps.register(mcp)
info.register(mcp)
workflows.register(mcp)


def main() -> None:
    """Run the MCP server with STDIO transport."""
    validate_azure_config()
    logger.info("Starting Intune MCP Server...")
    logger.info(
        f"API request logs will be written to: "
        f"{os.path.abspath(os.getenv('LOG_FILE_PATH', './api_requests.log'))}"
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
