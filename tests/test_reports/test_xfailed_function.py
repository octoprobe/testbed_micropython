"""
'xfailed_master_42.py' must return exactly the same as 'xfailed_master_42.json'.
"""

import itertools
import pathlib

from xfailed_master_42 import xfailed

from testbed_micropython.report_test.util_testreport import Data
from testbed_micropython.report_test.util_xfailed import XFailedFile
from testbed_micropython.report_test.util_xfailed_function import XFailedTest

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
FILENAME_JSON = DIRECTORY_OF_THIS_FILE / "xfailed_master_42.json"
DIRECTORY_TESTCASE = DIRECTORY_OF_THIS_FILE / "reports" / "selfhosted_testrun_810"


def test_same_as_json() -> None:
    """
    Compare every combination of testgroup, test and board of
    the testcase and the json file.
    """
    xfailed_file = XFailedFile.factory(filename=FILENAME_JSON)
    data = Data.gather_json_files(
        directory_results=DIRECTORY_TESTCASE,
        filename_xfailed_file=FILENAME_JSON,
    )

    testgroups = {g.testgroup for g in data.testgroups}
    names = {o.name for g in data.testgroups for o in g.outcomes}
    # board_variant -> mcu
    boards = {g.board_variant: g.tentacle_mcu for g in data.testgroups}
    expected: set[tuple[str, str, str]] = set()
    for testgroup, group in xfailed_file.xfailed_list.items():
        testgroups.add(testgroup)
        for name, board_variants in group.items():
            names.add(name)
            for board_variant in board_variants:
                boards.setdefault(board_variant, "")
                expected.add((testgroup, name, board_variant))

    actual = {
        (testgroup, name, board_variant)
        for testgroup, name, board_variant in itertools.product(
            testgroups, names, boards
        )
        if xfailed(
            XFailedTest(
                testgroup=testgroup,
                name=name,
                board_variant=board_variant,
                mcu=boards[board_variant],
            )
        )
    }
    assert len(expected) == 5
    assert actual == expected
