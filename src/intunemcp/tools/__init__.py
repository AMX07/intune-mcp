"""MCP tool definitions for Intune/Entra ID operations."""

from mcp.types import ToolAnnotations

# Shared annotation for all read-only tools
READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,  # calls external Microsoft Graph API
)
