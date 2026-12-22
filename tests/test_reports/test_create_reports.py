"""
create_reports(): 'uptodate', recreate, failure.
"""

import json
import pathlib
import shutil

import pytest

from testbed_micropython.report_test import util_constants
from testbed_micropython.report_test.util_create_reports import (
    create_reports,
    is_uptodate,
)

DIRECTORY_TESTCASE = (
    pathlib.Path(__file__).parent / "reports" / "selfhosted_testrun_810"
)
ACTION_URL = "https://github.com/octoprobe/testbed_micropython/actions/runs/4711"


def _create(directory: pathlib.Path, action_url: str | None = None) -> None:  # pylint: disable=reimported,redefined-outer-name
    create_reports(
        directory_results=directory,
        label=directory.name,
        url_reports=util_constants.URL_REPORTS,
        action_url=action_url,
    )


@pytest.fixture
def directory(tmp_path: pathlib.Path) -> pathlib.Path:
    directory = tmp_path / DIRECTORY_TESTCASE.name
    shutil.copytree(DIRECTORY_TESTCASE, directory)
    (directory / util_constants.FILENAME_UPTODATE).unlink(missing_ok=True)
    return directory


def test_recreate_keeps_action_url(directory: pathlib.Path) -> None:
    assert not is_uptodate(directory)
    _create(directory, action_url=ACTION_URL)
    assert is_uptodate(directory)

    (directory / util_constants.FILENAME_UPTODATE).unlink()
    assert not is_uptodate(directory)
    _create(directory)
    assert is_uptodate(directory)
    filename_include = (
        directory / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE
    )
    assert ACTION_URL in filename_include.read_text()


def test_failure_keeps_previous_reports(directory: pathlib.Path) -> None:
    _create(directory)
    (directory / util_constants.FILENAME_UPTODATE).unlink()

    (directory / util_constants.FILENAME_CONTEXT_JSON).write_text("{ corrupt")
    with pytest.raises(json.JSONDecodeError):
        _create(directory)
    assert not is_uptodate(directory)
    (directory / util_constants.FILENAME_UPTODATE).touch()
    assert is_uptodate(directory), "The previous reports must still exist"
