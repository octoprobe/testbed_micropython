import markdown2

from .util_html import HTML_STYLE


def md_escape(md: str) -> str:
    r"""
    Markdown will write 'TEST_XY' as 'TEST<italic>XY'.
    We escape using '\_'
    See:
    https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#ignoring-markdown-formatting
    https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#styling-text
    """
    for c in "[]*_<>":
        md = md.replace(c, "\\" + c)
    return md


# See: https://github.com/trentm/python-markdown2/wiki/Extras
_MARKDOWN = markdown2.Markdown(
    extras=[
        "tables",  # Tables using the same format as GFM and PHP-Markdown Extra.
        "footnotes",  # support footnotes as in use on daringfireball.net and implemented in other Markdown processors (tho not in Markdown.pl v1.0.1).
        "target-blank-links",  # Add target="_blank" to all <a> tags with an href. This causes the link to be opened in a new tab upon a click.
        # "html-classes",  # Takes a dict mapping html tag names (lowercase) to a string to use for a "class" tag attribute. Currently only supports "pre", "code", "table" and "img" tags. Add an issue if you require this for other tags.
    ]
)

_HTML_BODY = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>[[TITLE]]</title>
<style>[[STYLE]]</style>
</head>
<body>
[[BODY]]
</body>
</html>
"""


def markdown2html(markdown_content: str, title: str) -> str:
    # Convert Markdown to HTML
    html_content = _MARKDOWN.convert(markdown_content)
    html_content = html_content.replace("<code>", "<pre><code>").replace(
        "</code>", "</code></pre>"
    )
    # Return the HTML content
    return (
        _HTML_BODY.replace("[[STYLE]]", HTML_STYLE)
        .replace("[[TITLE]]", title)
        .replace("[[BODY]]", html_content)
    )
