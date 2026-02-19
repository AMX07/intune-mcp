"""Serialization helpers for Microsoft Graph objects."""

from typing import Any

from msgraph.generated.models.user import User


def serialize_user(user: User) -> dict[str, Any]:
    """Convert a User object to a serializable dictionary."""
    return {
        "id": user.id,
        "displayName": user.display_name,
        "userPrincipalName": user.user_principal_name,
        "mail": user.mail,
        "jobTitle": user.job_title,
        "department": user.department,
        "officeLocation": user.office_location,
    }
