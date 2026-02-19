"""Environment loading, logging setup, and Azure credential validation."""

import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()

# --- Logging Configuration ---

# Main logger to stderr (never use print() for STDIO servers)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("intunemcp")

# --- Azure Configuration ---

AZURE_CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
AZURE_TENANT_ID = os.getenv("AZURE_TENANT_ID")
AZURE_CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET")
LOG_FILE_PATH = os.getenv("LOG_FILE_PATH", "./api_requests.log")


def validate_azure_config() -> None:
    """Validate required Azure credentials are present. Exits if missing."""
    if not AZURE_CLIENT_ID or not AZURE_TENANT_ID or not AZURE_CLIENT_SECRET:
        logger.error(
            "AZURE_CLIENT_ID, AZURE_TENANT_ID, and AZURE_CLIENT_SECRET must be set in environment"
        )
        sys.exit(1)
