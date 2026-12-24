"""DOM extraction and simplification for LLM consumption."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from bs4 import BeautifulSoup, Tag, NavigableString


@dataclass
class InteractiveElement:
    """An interactive DOM element with an assigned numeric ID."""
    id: int
    tag: str
    type: str | None = None
    text: str = ""
    href: str | None = None
    placeholder: str | None = None
    name: str | None = None
    value: str | None = None
    aria_label: str | None = None
    role: str | None = None
    selector: str = ""
    options: list[str] = field(default_factory=list)

    def to_simplified(self) -> str:
        """Convert to simplified text representation for the LLM."""
        parts = [f"[{self.id}]"]
        attrs = []
        if self.type:
            attrs.append(f'type="{self.type}"')
        if self.href:
            href = self.href[:100] + "..." if len(self.href) > 100 else self.href
            attrs.append(f'href="{href}"')
        if self.placeholder:
            attrs.append(f'placeholder="{self.placeholder}"')
        if self.name:
            attrs.append(f'name="{self.name}"')
        if self.value:
            attrs.append(f'value="{self.value}"')
        if self.aria_label:
            attrs.append(f'aria-label="{self.aria_label}"')
        if self.role and self.role != self.tag:
            attrs.append(f'role="{self.role}"')

        attr_str = " " + " ".join(attrs) if attrs else ""
        text = self.text.strip()[:80] if self.text else ""

        if self.tag == "select" and self.options:
            option_lines = "\n".join(f"      <option> {opt} </option>" for opt in self.options[:10])
            if len(self.options) > 10:
                option_lines += f"\n      ... ({len(self.options) - 10} more options)"
            return f"[{self.id}] <{self.tag}{attr_str}>\n{option_lines}\n    </{self.tag}>"

        if text:
            return f"[{self.id}] <{self.tag}{attr_str}> {text} </{self.tag}>"
        return f"[{self.id}] <{self.tag}{attr_str} />"


@dataclass
class ParsedDOM:
    """Parsed and simplified DOM representation."""
    interactive_elements: list[InteractiveElement]
    page_text: str
    links_count: int = 0
    inputs_count: int = 0
    buttons_count: int = 0

    def to_simplified_text(self, max_elements: int = 100) -> str:
        """Convert to simplified text for LLM context."""
        elements = self.interactive_elements[:max_elements]
        lines = [elem.to_simplified() for elem in elements]
        if len(self.interactive_elements) > max_elements:
            lines.append(
                f"\n... and {len(self.interactive_elements) - max_elements} more interactive elements"
            )
        return "\n".join(lines)

    def get_element_by_id(self, element_id: int) -> InteractiveElement | None:
        """Find an interactive element by its assigned ID."""
        for elem in self.interactive_elements:
            if elem.id == element_id:
                return elem
        return None

    def get_content_summary(self, max_length: int = 1500) -> str:
        """Get a summary of the page's text content."""
        text = self.page_text.strip()
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r" {2,}", " ", text)
        if len(text) > max_length:
            text = text[:max_length] + "..."
        return text


INTERACTIVE_TAGS = {"a", "button", "input", "select", "textarea"}
INTERACTIVE_ROLES = {"button", "link", "textbox", "checkbox", "radio", "combobox", "tab", "menuitem"}
SKIP_TAGS = {"script", "style", "noscript", "svg", "path", "meta", "link", "head"}


class DOMParser:
    """Parses HTML DOM into a simplified representation with interactive elements."""

    def __init__(self, max_elements: int = 150):
        self.max_elements = max_elements

    def parse(self, html: str) -> ParsedDOM:
        """Parse HTML content into a simplified DOM representation."""
        soup = BeautifulSoup(html, "lxml")

        for tag in soup.find_all(SKIP_TAGS):
            tag.decompose()

        interactive_elements: list[InteractiveElement] = []
        element_id = 1
        links_count = 0
        inputs_count = 0
        buttons_count = 0

        for tag in soup.find_all(True):
            if not isinstance(tag, Tag):
                continue
            if element_id > self.max_elements:
                break

            is_interactive = False
            tag_name = tag.name.lower()

            if tag_name in INTERACTIVE_TAGS:
                is_interactive = True
            elif tag.get("role") in INTERACTIVE_ROLES:
                is_interactive = True
            elif tag.get("onclick") or tag.get("tabindex"):
                is_interactive = True
            elif tag.get("contenteditable") == "true":
                is_interactive = True

            if not is_interactive:
                continue

            if tag_name == "input" and tag.get("type") == "hidden":
                continue

            elem = self._extract_element(tag, element_id)
            interactive_elements.append(elem)
            element_id += 1

            if tag_name == "a":
                links_count += 1
            elif tag_name in ("input", "textarea"):
                inputs_count += 1
            elif tag_name == "button":
                buttons_count += 1

        page_text = self._extract_text(soup)

        return ParsedDOM(
            interactive_elements=interactive_elements,
            page_text=page_text,
            links_count=links_count,
            inputs_count=inputs_count,
            buttons_count=buttons_count,
        )

    def _extract_element(self, tag: Tag, element_id: int) -> InteractiveElement:
        """Extract an interactive element's properties."""
        text = tag.get_text(strip=True)[:100] if tag.string or tag.strings else ""
        if not text:
            text = " ".join(tag.stripped_strings)[:100]

        options = []
        if tag.name == "select":
            for option in tag.find_all("option"):
                opt_text = option.get_text(strip=True)
                if opt_text:
                    options.append(opt_text)

        selector = self._build_selector(tag)

        return InteractiveElement(
            id=element_id,
            tag=tag.name,
            type=tag.get("type"),
            text=text,
            href=tag.get("href"),
            placeholder=tag.get("placeholder"),
            name=tag.get("name"),
            value=tag.get("value"),
            aria_label=tag.get("aria-label"),
            role=tag.get("role"),
            selector=selector,
            options=options,
        )

    def _build_selector(self, tag: Tag) -> str:
        """Build a CSS selector for the element."""
        if tag.get("id"):
            return f"#{tag['id']}"

        parts = [tag.name]
        if tag.get("name"):
            parts.append(f'[name="{tag["name"]}"]')
        elif tag.get("type"):
            parts.append(f'[type="{tag["type"]}"]')

        if tag.get("class"):
            classes = tag["class"]
            if isinstance(classes, list):
                for cls in classes[:2]:
                    parts.append(f".{cls}")
            else:
                parts.append(f".{classes}")

        if tag.get("aria-label"):
            parts.append(f'[aria-label="{tag["aria-label"]}"]')

        return "".join(parts)

    def _extract_text(self, soup: BeautifulSoup) -> str:
        """Extract readable text content from the page."""
        body = soup.find("body")
        if not body:
            body = soup

        texts = []
        for element in body.descendants:
            if isinstance(element, NavigableString):
                text = element.strip()
                if text and element.parent.name not in SKIP_TAGS:
                    texts.append(text)

        return "\n".join(texts)
