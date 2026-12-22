"""
Create all reports of a testrun and mark them as 'uptodate'.

Used by 'mptest report', 'mptest reports' and by the webserver, see testbed_micropython_reports/app/main.py.
"""

from __future__ import annotations

import gzip
import logging
import pathlib

from bs4 import BeautifulSoup

from . import util_constants, util_xfailed
from .renderer import LABEL_GITHUB_ACTION, ReportRenderer
from .util_detail_report_json import DetailReport

logger = logging.getLogger(__name__)

FILENAMES_REPORTS = (
    util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_JSON_GZ,
    util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE,
    util_constants.FILENAME_OCTOPROBE_PR_REPORT,
)
"""
The reports which are valid if 'uptodate' exists.
"""


def is_uptodate(directory_results: pathlib.Path) -> bool:
    """
    A missing report is handled as if 'uptodate' was missing.
    """
    return all(
        (directory_results / filename).is_file()
        for filename in (util_constants.FILENAME_UPTODATE, *FILENAMES_REPORTS)
    )


def _previous_action_url(directory_results: pathlib.Path) -> str | None:
    """
    The link to the github action is only known by the caller of 'mptest report --action-url'.
    When the reports are recreated, take it from the previous report.
    """
    filename = (
        directory_results / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE
    )
    if not filename.is_file():
        return None
    soup = BeautifulSoup(filename.read_text(encoding="utf-8"), "html.parser")
    for link in soup.find_all("a", href=True):
        if link.get_text(strip=True) == LABEL_GITHUB_ACTION:
            return str(link["href"])
    return None


def create_reports(
    *,
    directory_results: pathlib.Path,
    label: str,
    url_reports: str,
    action_url: str | None = None,
    filename_xfailed_file: pathlib.Path = util_xfailed.FILENAME_XFAILED_FILE,
) -> None:
    """
    Create FILENAMES_REPORTS and finally 'uptodate'.

    action_url: None: Keep the link of the previous report.
    """
    if action_url is None:
        action_url = _previous_action_url(directory_results)

    # Everything which may fail comes first: The previous reports are still in place.
    renderer = ReportRenderer(
        directory_results=directory_results,
        label=label,
        url_reports=url_reports,
        filename_xfailed_file=filename_xfailed_file,
    )
    report = DetailReport.factory(
        directory_testresults=directory_results,
        label=label,
        filename_xfailed_file=filename_xfailed_file,
    )
    # mtime=0: the same json results in the same bytes
    json_gz = gzip.compress(report.json(indent=None).encode("utf-8"), mtime=0)

    renderer.write_xfailed_template()
    # Removes 'uptodate' and all previous reports: The json must be written afterwards.
    renderer.render(action_url=action_url)
    (
        directory_results / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_JSON_GZ
    ).write_bytes(json_gz)

    # Must be the last file written
    (directory_results / util_constants.FILENAME_UPTODATE).touch()
