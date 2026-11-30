"""
A testcase should include
* pass
* fail
* flaky (pass & fail)
* skip

Testsgroups errors - ignored and retried
   https://reports.octoprobe.org/github_selfhosted_testrun_810
Testsgroups errors
   No report found...

testdata_testrun_810 has been take from a real report but
* trimmed
* edited to provide more special cases
"""

import logging
import pathlib

import pytest

from testbed_micropython.report_test import util_constants
from testbed_micropython.report_test.renderer import ReportRenderer
from testbed_micropython.util_pytest_git import assert_git_unchanged

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent

_DIRECTORIES_TESTCASE = sorted(
    directory
    for directory in DIRECTORY_OF_THIS_FILE.glob("testdata_*")
    if directory.is_dir()
)


def init_logging() -> None:
    logging.basicConfig()


def _test_report_summary(directory_testcase: pathlib.Path) -> None:
    assert isinstance(directory_testcase, pathlib.Path)
    init_logging()

    filename_report = (
        directory_testcase
        / f"{util_constants.FILENAME_OCTOPROBE_SUMMARY_REPORT_STEM}.html"
    )
    filename_report.unlink(missing_ok=True)

    renderer = ReportRenderer(
        directory_results=directory_testcase,
        label=f"Label {directory_testcase.stem}",
        url_reports="http://localhost:8000",
        xfail_file=None,
    )
    renderer.write_xfail_template()
    renderer.render(action_url=None)

    assert_git_unchanged(filename_report)


@pytest.mark.parametrize(
    "directory_testcase",
    _DIRECTORIES_TESTCASE,
    ids=lambda directory_testcase: directory_testcase.name,
)
def test_report_summary(directory_testcase: pathlib.Path) -> None:
    _test_report_summary(directory_testcase=directory_testcase)


if __name__ == "__main__":
    for _directory_testcase in _DIRECTORIES_TESTCASE:
        _test_report_summary(directory_testcase=_directory_testcase)
