"""HTML and data parsing helpers."""

from __future__ import annotations

from bs4 import BeautifulSoup, Tag


def parse_html(html: str) -> BeautifulSoup:
    """Parse HTML string into a BeautifulSoup object using lxml.

    Args:
        html: Raw HTML string.

    Returns:
        Parsed BeautifulSoup object.
    """
    return BeautifulSoup(html, "lxml")


def find_table(soup: BeautifulSoup, css_selector: str | None = None) -> Tag | None:
    """Find the first table in the parsed HTML.

    Args:
        soup: Parsed BeautifulSoup.
        css_selector: Optional CSS selector to narrow the search.

    Returns:
        The found <table> tag, or None.
    """
    if css_selector:
        return soup.select_one(css_selector)
    return soup.find("table")


def table_to_rows(table: Tag) -> list[list[str]]:
    """Convert an HTML <table> to a list of rows (list of lists of strings).

    Args:
        table: A BeautifulSoup Tag representing a <table>.

    Returns:
        List of rows, each row is a list of cell text values.
    """
    rows: list[list[str]] = []
    for tr in table.find_all("tr"):
        cells: list[str] = []
        for cell in tr.find_all(["td", "th"]):
            text = cell.get_text(strip=True)
            cells.append(text)
        if cells:  # skip completely empty rows
            rows.append(cells)
    return rows


def clean_number(raw: str) -> str:
    """Clean a Thai-formatted number string into a parseable form.

    Handles Thai number conventions: comma as thousand separator,
    no space, removes currency symbols and non-numeric chars except '.' and '-'.

    Args:
        raw: Raw number string, e.g. "1,234.56" or "-12.5" or "฿350.00".

    Returns:
        Cleaned string ready for float conversion, e.g. "1234.56".
    """
    # Remove common currency symbols and whitespace
    cleaned = raw.replace("฿", "").replace("$", "").replace(" ", "").replace(",", "")
    return cleaned


def safe_float(raw: str, default: float | None = None) -> float | None:
    """Safely convert a string to float, returning default on failure.

    Args:
        raw: Raw number string.
        default: Value to return if conversion fails.

    Returns:
        Float value or default.
    """
    try:
        return float(clean_number(raw))
    except (ValueError, TypeError):
        return default


def safe_int(raw: str, default: int | None = None) -> int | None:
    """Safely convert a string to int, returning default on failure.

    Args:
        raw: Raw number string.
        default: Value to return if conversion fails.

    Returns:
        Int value or default.
    """
    try:
        return int(clean_number(raw))
    except (ValueError, TypeError):
        return default
