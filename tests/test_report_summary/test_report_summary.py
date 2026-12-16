"""
A testcase should include
* pass
* fail
* flaky (pass & fail)
* skip

Testgroup errors - ignored and retried
   https://reports.octoprobe.org/github_selfhosted_testrun_810
Testsgroups errors
   No report found...

selfhosted_testrun_810 has been take from a real report but
* trimmed
* edited to provide more special cases
"""

import logging
import pathlib

import pytest

from testbed_micropython.report_test import util_constants, util_html_prettify
from testbed_micropython.report_test.renderer import ReportRenderer
from testbed_micropython.util_pytest_git import assert_git_unchanged

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent

# Marks some tests of the reference data as xfailed: same as test_report_detail.py.
FILENAME_XFAIL = DIRECTORY_OF_THIS_FILE / "xfail_master_42.json"

_DIRECTORIES_TESTCASE = sorted(
    directory
    for directory in (DIRECTORY_OF_THIS_FILE / "reports").glob("*")
    if directory.is_dir()
)


def init_logging() -> None:
    logging.basicConfig()


def _test_report_summary(directory_testcase: pathlib.Path) -> None:
    assert isinstance(directory_testcase, pathlib.Path)
    init_logging()

    stems = [
        util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM,
    ]
    if util_constants.SKIP_OCTOPROBE_SUMMARY_REPORT:
        stems.append(util_constants.FILENAME_OCTOPROBE_SUMMARY_REPORT_STEM)
    filenames = [directory_testcase / f"{stem}.html" for stem in stems]
    filenames.append(
        directory_testcase / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE
    )
    for filename in filenames:
        filename.unlink(missing_ok=True)

    renderer = ReportRenderer(
        directory_results=directory_testcase,
        label=directory_testcase.stem,
        url_reports="http://localhost:8000",
        xfail_file=str(FILENAME_XFAIL),
    )
    renderer.write_xfail_template()
    renderer.render(
        action_url="https://github.com/octoprobe/testbed_micropython/actions/runs/14647476492"
    )

    for filename in filenames:
        util_html_prettify.prettify(filename_html=filename, remove_styles=False)
    for filename in filenames:
        assert_git_unchanged(filename)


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
