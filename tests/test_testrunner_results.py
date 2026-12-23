"""
A crashed testrunner must not be reported as success.
"""

import pathlib

import pytest
from octoprobe.util_baseclasses import OctoprobeTestException

from testbed_micropython.mptest.util_testrunner import _assert_results_written
from testbed_micropython.report_test.util_testreport import FILENAME_RESULTS_JSON


def test_results_written(tmp_path: pathlib.Path) -> None:
    (tmp_path / FILENAME_RESULTS_JSON).write_text('{"results": []}')
    _assert_results_written(directory_test=tmp_path)


def test_results_missing(tmp_path: pathlib.Path) -> None:
    with pytest.raises(OctoprobeTestException, match="crashed"):
        _assert_results_written(directory_test=tmp_path)
