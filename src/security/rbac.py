# src/security/rbac.py
"""
Role-Based Access Control (RBAC) enforcement layer.
Checks user permissions before any document retrieval.
"""

import json
from pathlib import Path
from typing import Optional
from loguru import logger


class RBACManager:
    def __init__(self, policies_dir: str = "./data/policies"):
        self.policies_dir = Path(policies_dir)
        self._access_policies: dict = {}
        self._user_roles: dict = {}
        self._load_policies()

    def _load_policies(self):
        """Load access policies and user-role mappings from disk."""
        try:
            with open(self.policies_dir / "access_policies.json") as f:
                self._access_policies = json.load(f)
            with open(self.policies_dir / "user_roles.json") as f:
                self._user_roles = json.load(f)
            logger.info("RBAC policies loaded successfully")
        except FileNotFoundError as e:
            logger.warning(f"Policy file not found: {e}. Run scripts/generate_data.py first.")
            self._access_policies = {"data_sources": {}}
            self._user_roles = {"users": {}}

    def reload(self):
        """Hot-reload policies without restarting."""
        self._load_policies()

    def get_user_roles(self, user_email: str) -> list[str]:
        """Return list of roles for a user."""
        users = self._user_roles.get("users", {})
        user = users.get(user_email)
        if not user:
            logger.warning(f"Unknown user: {user_email}")
            return []
        return user.get("roles", [])

    def can_access(self, user_email: str, data_source: str) -> bool:
        """Check if a user can access a data source."""
        user_roles = set(self.get_user_roles(user_email))

        # Admin / wildcard role
        if "*" in user_roles:
            return True

        sources = self._access_policies.get("data_sources", {})
        source_policy = sources.get(data_source)
        if not source_policy:
            logger.warning(f"No policy found for data source: {data_source}")
            return False  # deny by default

        allowed_roles = source_policy.get("allowed_roles", [])

        # Public source
        if "*" in allowed_roles:
            return True

        # Role intersection
        return bool(user_roles.intersection(set(allowed_roles)))

    def filter_accessible_sources(self, user_email: str, requested_sources: list[str]) -> list[str]:
        """Filter a list of sources down to what the user can access."""
        accessible = [s for s in requested_sources if self.can_access(user_email, s)]
        denied = set(requested_sources) - set(accessible)
        if denied:
            logger.warning(f"User {user_email} denied access to: {denied}")
        return accessible

    def get_source_sensitivity(self, data_source: str) -> str:
        """Return sensitivity level of a data source."""
        sources = self._access_policies.get("data_sources", {})
        return sources.get(data_source, {}).get("sensitivity", "unknown")

    def get_all_accessible_sources(self, user_email: str) -> list[str]:
        """Return all data sources the user can access."""
        all_sources = list(self._access_policies.get("data_sources", {}).keys())
        return self.filter_accessible_sources(user_email, all_sources)
