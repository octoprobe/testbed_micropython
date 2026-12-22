"""
The reports of a testrun, compared with the files committed in git.

* octoprobe_pr_report.html: see ReportRenderer
* octoprobe_detail_report_include.html: see ReportRenderer
* octoprobe_detail_report.json: see testbed_micropython.report_test.util_detail_report_json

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
from testbed_micropython.report_test.util_baseclasses import ResultContext
from testbed_micropython.report_test.util_detail_report_json import DetailReport
from testbed_micropython.util_pytest_git import assert_git_unchanged

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent

_DIRECTORIES_TESTCASE = sorted(
    directory
    for directory in (DIRECTORY_OF_THIS_FILE / "reports").glob("*")
    if directory.is_dir()
)


def init_logging() -> None:
    logging.basicConfig()


def _xfailed_file_obsolete(*, directory_testcase: pathlib.Path) -> str | None:
    """
    'context.json' of the reference data selects 'xfailed_master_42.json':
    It is in the directory of this file.
    """
    result_context = ResultContext.factory(
        directory_testcase / util_constants.FILENAME_CONTEXT_JSON
    )
    if result_context.xfailed_file is None:
        return None
    return str(DIRECTORY_OF_THIS_FILE / result_context.xfailed_file)


FILENAME_XFAILED_FILE = DIRECTORY_OF_THIS_FILE / "xfailed_master_42.json"


def _test_reports(directory_testcase: pathlib.Path) -> None:
    assert isinstance(directory_testcase, pathlib.Path)
    init_logging()

    # ReportRenderer.render() deletes all 'octoprobe_detail_report*' files:
    # It must run before the detail report json is written.
    filenames_html = [
        directory_testcase / f"{util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM}.html",
        directory_testcase / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE,
    ]
    for filename in filenames_html:
        filename.unlink(missing_ok=True)

    renderer = ReportRenderer(
        directory_results=directory_testcase,
        label=directory_testcase.stem,
        url_reports="http://localhost:8000",
        filename_xfailed_file=FILENAME_XFAILED_FILE,
    )
    renderer.write_xfailed_template()
    renderer.render(
        action_url="https://github.com/octoprobe/testbed_micropython/actions/runs/14647476492"
    )
    for filename in filenames_html:
        util_html_prettify.prettify(filename_html=filename, remove_styles=False)

    filename_json = (
        directory_testcase
        / f"{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.json"
    )
    filename_json.unlink(missing_ok=True)
    report = DetailReport.factory(
        directory_testresults=directory_testcase,
        label=directory_testcase.stem,
        filename_xfailed_file=FILENAME_XFAILED_FILE,
    )
    filename_json.write_text(report.json() + "\n")

    for filename in [*filenames_html, filename_json]:
        assert_git_unchanged(filename)


@pytest.mark.parametrize(
    "directory_testcase",
    _DIRECTORIES_TESTCASE,
    ids=lambda directory_testcase: directory_testcase.name,
)
def test_reports(directory_testcase: pathlib.Path) -> None:
    _test_reports(directory_testcase=directory_testcase)


if __name__ == "__main__":
    for _directory_testcase in _DIRECTORIES_TESTCASE:
        _test_reports(directory_testcase=_directory_testcase)
