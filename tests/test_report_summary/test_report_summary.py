"""
A testcase should include
* pass
* fail
* flaky (pass & fail)
* skip

Testgroups errors - ignored and retried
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
from bs4 import BeautifulSoup
from bs4.formatter import HTMLFormatter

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


def prettify(filename_html: pathlib.Path, remove_styles: bool) -> None:
    """
    defined, stable formatting (one tag per line, indented)
    """
    assert isinstance(filename_html, pathlib.Path)
    soup = BeautifulSoup(filename_html.read_text(), "html.parser")
    if remove_styles:
        for tag in soup.find_all("style"):
            tag.decompose()
        for tag in soup.find_all(style=True):
            del tag["style"]
        for link in soup.find_all("a"):
            # target="_blank"
            link.attrs.pop("target", None)
            # rel="noopener"
            link.attrs.pop("rel", None)
        for tag in soup.find_all("strong"):
            # <strong>
            #   <a href="http://localhost:8000/Label testdata_testrun_810/RUN-TESTS_EXTMOD_HARDWARE@1133-TEENSY40,c/logger_20_info.log">
            #     FAIL
            #   </a>
            # </strong>
            tag.unwrap()
        for tag in soup.find_all("em"):
            # <em>
            #   <a href="http://localhost:8000/Label testdata_testrun_810/RUN-TESTS_EXTMOD_HARDWARE@3c2a-ARDUINO_NANO_33,a/logger_20_info.log">
            #     skip
            #   </a>
            # </em>
            tag.unwrap()
    filename_html.write_text(soup.prettify(formatter=HTMLFormatter(indent=2)))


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
        label=f"Label {directory_testcase.stem}",
        url_reports="http://localhost:8000",
        xfail_file=None,
    )
    renderer.write_xfail_template()
    renderer.render(action_url=None)

    for filename in filenames:
        prettify(filename_html=filename, remove_styles=False)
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
