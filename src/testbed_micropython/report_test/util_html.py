from __future__ import annotations

from dominate import tags

HTML_STYLE = """
body {
    font-family: 'Arial', Verdana, sans-serif;
    font-size: 14px;
}
table, th, td {
  border: 1px solid black;
  border-collapse: collapse;
  padding: 4px;
}
"""


def link(label: str, href: str, title: str | None = None) -> tags.a:
    """
    A link which opens in a new tab.
    """
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    return tags.a(label, href=href, target="_blank", rel="noopener", **kwargs)
