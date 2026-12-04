"""
The json data of the detail report.

See: testbed_micropython.report_test.util_detail_report_json
"""

import json
import pathlib

import pytest

from testbed_micropython.report_test import util_constants
from testbed_micropython.report_test.util_detail_report_json import get_json
from testbed_micropython.util_pytest_git import assert_git_unchanged

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent

_DIRECTORIES_TESTCASE = sorted(
    directory
    for directory in DIRECTORY_OF_THIS_FILE.glob("testdata_*")
    if directory.is_dir()
)


def _test_report_detail(directory_testcase: pathlib.Path) -> None:
    assert isinstance(directory_testcase, pathlib.Path)

    filename_json = (
        directory_testcase
        / f"{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.json"
    )
    filename_json.unlink(missing_ok=True)

    data = get_json(
        directory_testresults=directory_testcase,
        label=f"Label {directory_testcase.stem}",
        url_reports="http://localhost:8000",
    )
    filename_json.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")

    assert_git_unchanged(filename_json)


@pytest.mark.parametrize(
    "directory_testcase",
    _DIRECTORIES_TESTCASE,
    ids=lambda directory_testcase: directory_testcase.name,
)
def test_report_detail(directory_testcase: pathlib.Path) -> None:
    _test_report_detail(directory_testcase=directory_testcase)


if __name__ == "__main__":
    for _directory_testcase in _DIRECTORIES_TESTCASE:
        _test_report_detail(directory_testcase=_directory_testcase)
