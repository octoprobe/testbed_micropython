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
th, td {
  text-align: center;
}
td.left {
  /* The leftmost non-dynamic columns, for example the test name */
  text-align: left;
}
th {
  background-color: #eef3f8;
}
a.icon-link {
  text-decoration: none;
}
/* Unicode symbol rendered bigger */
.icon-big {
  font-size: 1.3em;
  line-height: 1;
}
/* Rotate text by 90 degrees.
   Applied to a <span> inside the cell: the cell keeps its normal
   writing-mode, so 'text-align: center' centers the span horizontally. */
.rot90 {
  display: inline-block;
  writing-mode: vertical-rl;
  transform: rotate(180deg);
  white-space: nowrap;
}
/* The cell containing rotated text.
   The rotated text reads bottom to top: 'bottom' aligns the start of the text. */
th.rot90-cell {
  vertical-align: bottom;
}
summary {
  cursor: pointer;
}
summary.fut {
  font-size: 1.17em;
  margin: 1em 0;
}
summary.testrunspec {
  margin: 0.5em 0;
}
"""

HTML_SCRIPT_OPEN_DETAILS = """
// Open all <details> containing the anchor - the anchor would not be visible otherwise.
function openDetailsForHash() {
    if (!location.hash) {
        return;
    }
    const target = document.getElementById(decodeURIComponent(location.hash.substring(1)));
    if (target === null) {
        return;
    }
    for (let e = target; e !== null; e = e.parentElement) {
        if (e.tagName === "DETAILS") {
            e.open = true;
        }
    }
    target.scrollIntoView();
}
window.addEventListener("hashchange", openDetailsForHash);
window.addEventListener("DOMContentLoaded", openDetailsForHash);
"""


def link(
    label: str,
    href: str,
    title: str | None = None,
    *,
    cls: str | None = None,
) -> tags.a:
    """
    A link which opens in a new tab.
    """
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    if cls:
        kwargs["cls"] = cls
    return tags.a(label, href=href, target="_blank", rel="noopener", **kwargs)
