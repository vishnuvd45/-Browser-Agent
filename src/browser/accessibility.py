"""Accessibility tree extraction from browser pages."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AccessibilityNode:
    """A node in the accessibility tree."""
    role: str
    name: str = ""
    value: str = ""
    description: str = ""
    children: list[AccessibilityNode] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)
    level: int = 0

    def to_text(self, indent: int = 0) -> str:
        """Convert to indented text representation."""
        prefix = "  " * indent
        parts = [f"{prefix}[{self.role}]"]
        if self.name:
            parts.append(f'"{self.name}"')
        if self.value:
            parts.append(f'value="{self.value}"')
        for key, val in self.properties.items():
            if val is True:
                parts.append(key)
            elif val is not False and val is not None:
                parts.append(f"{key}={val}")

        line = " ".join(parts)
        lines = [line]
        for child in self.children:
            lines.append(child.to_text(indent + 1))
        return "\n".join(lines)


class AccessibilityExtractor:
    """Extracts accessibility tree from a Playwright page."""

    async def extract(self, page) -> AccessibilityNode:
        """Extract the full accessibility tree from a Playwright page."""
        try:
            snapshot = await page.accessibility.snapshot()
            if snapshot is None:
                return AccessibilityNode(role="document", name="Empty page")
            return self._parse_node(snapshot)
        except Exception as e:
            return AccessibilityNode(role="document", name=f"Error extracting: {e}")

    def _parse_node(self, node: dict, level: int = 0) -> AccessibilityNode:
        """Parse a raw accessibility node into our data structure."""
        properties = {}
        for key in ("checked", "disabled", "expanded", "focused",
                     "pressed", "selected", "required", "readonly"):
            if key in node:
                properties[key] = node[key]

        children = []
        for child in node.get("children", []):
            children.append(self._parse_node(child, level + 1))

        return AccessibilityNode(
            role=node.get("role", "unknown"),
            name=node.get("name", ""),
            value=node.get("value", ""),
            description=node.get("description", ""),
            children=children,
            properties=properties,
            level=level,
        )

    async def extract_simplified(self, page, max_depth: int = 5) -> str:
        """Extract a simplified text representation of the accessibility tree."""
        root = await self.extract(page)
        return self._simplify(root, max_depth=max_depth)

    def _simplify(self, node: AccessibilityNode, depth: int = 0, max_depth: int = 5) -> str:
        """Create a simplified text representation, skipping generic containers."""
        if depth > max_depth:
            return ""

        skip_roles = {"generic", "none", "presentation"}
        lines = []

        if node.role not in skip_roles and (node.name or node.value or node.properties):
            lines.append(node.to_text(indent=depth))
            child_depth = depth + 1
        else:
            child_depth = depth

        for child in node.children:
            child_text = self._simplify(child, child_depth, max_depth)
            if child_text:
                lines.append(child_text)

        return "\n".join(lines)
