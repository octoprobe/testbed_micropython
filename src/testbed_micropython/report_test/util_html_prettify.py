from __future__ import annotations

import logging
import pathlib

from bs4 import BeautifulSoup
from bs4.formatter import HTMLFormatter

logger = logging.getLogger(__name__)


def prettify(
    filename_html: pathlib.Path,
    remove_styles: bool,
    suffix: str = ".shtm",
) -> None:
    """
    defined, stable formatting (one tag per line, indented)

    remove_styles:
    The report attached to the github issue should not contain any styles.
    Also the title has to be removed.
    """
    assert isinstance(filename_html, pathlib.Path)
    soup = BeautifulSoup(filename_html.read_text(), "html.parser")
    if remove_styles:
        for tag in soup.find_all("title"):
            tag.decompose()
        for tag in soup.find_all("style"):
            tag.decompose()
        for tag in soup.find_all(style=True):
            del tag["style"]
        for tag in soup.find_all():
            tag.attrs.pop("class", None)
        for link in soup.find_all("a"):
            # target="_blank"
            link.attrs.pop("target", None)
            # rel="noopener"
            link.attrs.pop("rel", None)
        for tag in soup.find_all("strong"):
            # <strong>
            #   <a href="http://localhost:8000/Label selfhosted_testrun_810/RUN-TESTS_EXTMOD_HARDWARE@1133-TEENSY40,c/logger_20_info.log">
            #     FAIL
            #   </a>
            # </strong>
            tag.unwrap()
        for tag in soup.find_all("em"):
            # <em>
            #   <a href="http://localhost:8000/Label selfhosted_testrun_810/RUN-TESTS_EXTMOD_HARDWARE@3c2a-ARDUINO_NANO_33,a/logger_20_info.log">
            #     skip
            #   </a>
            # </em>
            tag.unwrap()
    filename_html.with_suffix(suffix).write_text(
        soup.prettify(formatter=HTMLFormatter(indent=2))
    )
