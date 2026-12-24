"""Tests for DOM parser."""

import pytest

from src.browser.dom_parser import DOMParser, ParsedDOM, InteractiveElement


@pytest.fixture
def parser():
    return DOMParser()


@pytest.fixture
def sample_html():
    return """
    <html>
    <head><title>Test Page</title></head>
    <body>
        <h1>Welcome to the Test Page</h1>
        <p>This is some content on the page.</p>
        <nav>
            <a href="/home">Home</a>
            <a href="/about">About Us</a>
            <a href="/contact">Contact</a>
        </nav>
        <form>
            <input type="text" name="search" placeholder="Search...">
            <input type="hidden" name="csrf" value="token123">
            <button type="submit">Search</button>
            <select name="category">
                <option>All</option>
                <option>News</option>
                <option>Images</option>
            </select>
        </form>
        <textarea name="comments" placeholder="Leave a comment"></textarea>
        <a href="/login">Login</a>
    </body>
    </html>
    """


def test_parse_finds_interactive_elements(parser, sample_html):
    result = parser.parse(sample_html)
    assert isinstance(result, ParsedDOM)
    assert len(result.interactive_elements) > 0


def test_parse_assigns_sequential_ids(parser, sample_html):
    result = parser.parse(sample_html)
    ids = [elem.id for elem in result.interactive_elements]
    assert ids == list(range(1, len(ids) + 1))


def test_parse_identifies_links(parser, sample_html):
    result = parser.parse(sample_html)
    links = [e for e in result.interactive_elements if e.tag == "a"]
    assert len(links) == 4  # Home, About, Contact, Login
    assert any(e.href == "/about" for e in links)


def test_parse_identifies_inputs(parser, sample_html):
    result = parser.parse(sample_html)
    inputs = [e for e in result.interactive_elements if e.tag == "input"]
    # Should skip hidden input
    assert len(inputs) == 1
    assert inputs[0].placeholder == "Search..."


def test_parse_identifies_buttons(parser, sample_html):
    result = parser.parse(sample_html)
    buttons = [e for e in result.interactive_elements if e.tag == "button"]
    assert len(buttons) == 1
    assert buttons[0].text == "Search"


def test_parse_identifies_selects(parser, sample_html):
    result = parser.parse(sample_html)
    selects = [e for e in result.interactive_elements if e.tag == "select"]
    assert len(selects) == 1
    assert selects[0].options == ["All", "News", "Images"]


def test_parse_extracts_text_content(parser, sample_html):
    result = parser.parse(sample_html)
    assert "Welcome to the Test Page" in result.page_text
    assert "This is some content" in result.page_text


def test_simplified_text_output(parser, sample_html):
    result = parser.parse(sample_html)
    simplified = result.to_simplified_text()
    assert "[1]" in simplified
    assert "href=" in simplified


def test_get_element_by_id(parser, sample_html):
    result = parser.parse(sample_html)
    elem = result.get_element_by_id(1)
    assert elem is not None
    assert elem.id == 1


def test_get_element_by_id_not_found(parser, sample_html):
    result = parser.parse(sample_html)
    elem = result.get_element_by_id(999)
    assert elem is None


def test_content_summary_truncation(parser, sample_html):
    result = parser.parse(sample_html)
    summary = result.get_content_summary(max_length=50)
    assert len(summary) <= 53  # 50 + "..."


def test_max_elements_limit():
    parser = DOMParser(max_elements=3)
    html = """
    <html><body>
        <a href="/1">Link 1</a>
        <a href="/2">Link 2</a>
        <a href="/3">Link 3</a>
        <a href="/4">Link 4</a>
        <a href="/5">Link 5</a>
    </body></html>
    """
    result = parser.parse(html)
    assert len(result.interactive_elements) == 3


def test_element_to_simplified():
    elem = InteractiveElement(
        id=1, tag="a", text="Click me", href="/page"
    )
    simplified = elem.to_simplified()
    assert "[1]" in simplified
    assert "Click me" in simplified
    assert 'href="/page"' in simplified


def test_select_element_to_simplified():
    elem = InteractiveElement(
        id=5, tag="select", name="size",
        options=["Small", "Medium", "Large"],
    )
    simplified = elem.to_simplified()
    assert "[5]" in simplified
    assert "Small" in simplified
    assert "Large" in simplified


def test_empty_html(parser):
    result = parser.parse("<html><body></body></html>")
    assert len(result.interactive_elements) == 0
    assert result.page_text.strip() == ""


def test_counts(parser, sample_html):
    result = parser.parse(sample_html)
    assert result.links_count > 0
    assert result.inputs_count > 0
    assert result.buttons_count > 0
