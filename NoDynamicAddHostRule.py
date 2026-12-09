"""Rule to detect add_host usage that creates new managed nodes in memory."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ansiblelint.rules import AnsibleLintRule

if TYPE_CHECKING:
    from ansiblelint.file_utils import Lintable
    from ansiblelint.utils import Task

# Matches {{ inventory_hostname }} with optional Jinja2 whitespace control (-/+)
# and surrounding whitespace/newlines (from YAML block scalars like > or |).
INVENTORY_HOSTNAME_RE = re.compile(
    r"^\s*\{\{[-+]?\s*inventory_hostname\s*[-+]?\}\}\s*$",
)

ADD_HOST_MODULES = frozenset(
    {
        "add_host",
        "ansible.builtin.add_host",
        "ansible.legacy.add_host",
    },
)


class NoDynamicAddHostRule(AnsibleLintRule):
    """Usage of add_host likely creates new managed nodes in memory."""

    id = "no-dynamic-add-host"
    description = (
        "Usage of add_host likely creates new managed nodes in memory "
        "that were absent in the starting inventory"
    )
    severity = "MEDIUM"
    tags = ["security", "inventory"]
    version_added = "1.0.0"
    version_changed = "1.0.0"

    def matchtask(
        self,
        task: Task,
        file: Lintable | None = None,
    ) -> bool | str:
        """Flag add_host tasks unless name/hostname is strictly inventory_hostname."""
        action = task.get("action")
        if not isinstance(action, dict):
            return False

        module = action.get("__ansible_module__", "")
        original_module = action.get("__ansible_module_original__", "")
        if module not in ADD_HOST_MODULES and original_module not in ADD_HOST_MODULES:
            return False

        # 'hostname' is an official Ansible alias for the 'name' parameter in add_host
        host_name = action.get("name", action.get("hostname"))

        if isinstance(host_name, str) and INVENTORY_HOSTNAME_RE.match(host_name):
            return False

        return True
