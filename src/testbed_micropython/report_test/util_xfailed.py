from __future__ import annotations

import dataclasses
import importlib.util
import json
import logging
import os
import pathlib

from .util_xfailed_function import XFailedFunction, XFailedTest

logger = logging.getLogger(__name__)

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_XFAILED = DIRECTORY_OF_THIS_FILE
"""
The directory of the xfailed files, for example 'xfailed_2026_12_22.py'.
'mptest report --xfailed=xfailed_2026_12_22.py' selects one of them.
"""

FILENAME_XFAILED_FILE = DIRECTORY_XFAILED / "xfailed_2026_12_22.py"
"""
The xfailed file applied to all detail reports: see XFailedFile.
"""

URL_DIRECTORY_XFAILED = "https://github.com/octoprobe/testbed_micropython/blob/main/src/testbed_micropython/report_test/"
"""
DIRECTORY_XFAILED in the git repo.
"""


def url_xfailed_file(filename: pathlib.Path) -> str | None:
    """
    The link to the xfailed file in the git repo.
    None: The file is not in DIRECTORY_XFAILED, for example a file of the tests.
    """
    if filename.parent.resolve() != DIRECTORY_XFAILED.resolve():
        return None
    return URL_DIRECTORY_XFAILED + filename.name


class XFailedGroup(dict[str, set[str]]):
    def add(self, board_variant: str, test_name: str) -> None:
        names = self.get(test_name, set())
        names.add(board_variant)
        self[test_name] = names

    @property
    def to_dict(self) -> dict[str, list[str]]:
        return {k: sorted(v) for k, v in self.items()}

    @staticmethod
    def from_dict(dict_group: dict[str, list[str]]) -> XFailedGroup:
        return XFailedGroup({k: set(v) for k, v in dict_group.items()})


class XFailedList(dict[str, XFailedGroup]):
    def get_group(self, testgroup: str) -> XFailedGroup:
        g = self.get(testgroup, None)
        if g is None:
            g = XFailedGroup()
        self[testgroup] = g
        return g

    @property
    def to_dict(self) -> dict[str, dict[str, list[str]]]:
        return {k: v.to_dict for k, v in self.items()}

    def write(self, filename: pathlib.Path) -> None:
        with filename.open("w") as f:
            json.dump(obj=self.to_dict, fp=f, sort_keys=True, indent=4)

    def match(self, testgroup: str, test_name: str, board_variant: str) -> bool:
        try:
            return board_variant in self[testgroup][test_name]
        except KeyError:
            return False

    @staticmethod
    def from_dict(dict_report: dict[str, dict[str, list[str]]]) -> XFailedList:
        return XFailedList(
            {k: XFailedGroup.from_dict(v) for k, v in dict_report.items()}
        )

    @staticmethod
    def factory(filename: pathlib.Path) -> XFailedList:
        with filename.open("r") as f:
            dict_report = json.load(fp=f)
            return XFailedList.from_dict(dict_report)


def load_xfailed_function(filename: pathlib.Path) -> XFailedFunction:
    """
    Load the function 'xfailed()' from a python file.
    """
    spec = importlib.util.spec_from_file_location(filename.stem, filename)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    function: XFailedFunction = module.xfailed
    return function


@dataclasses.dataclass(slots=True)
class XFailedFile:
    """
    Either a python file with a function 'xfailed()', example: xfailed_2026_12_22.py
    or a json file, example: tests/test_reports/xfailed_master_42.json
    """

    filename: pathlib.Path
    xfailed_list: XFailedList
    """
    Empty if 'filename' is a python file.
    """
    xfailed_function: XFailedFunction | None = None
    """
    None if 'filename' is a json file.
    """

    @staticmethod
    def factory(filename: pathlib.Path) -> XFailedFile:
        if filename.suffix == ".py":
            return XFailedFile(
                filename=filename,
                xfailed_list=XFailedList(),
                xfailed_function=load_xfailed_function(filename=filename),
            )
        return XFailedFile(
            filename=filename,
            xfailed_list=XFailedList.factory(filename=filename),
        )

    @staticmethod
    def factory_template(*, xfailed_file: str | None) -> XFailedFile | None:
        """
        xfailed_file: A filename in the directory environ['DIRECTORY_XFAILED'],
          default DIRECTORY_XFAILED. Example: 'xfailed_2026_12_22.py'.
          An absolute path is also accepted: 'directory / xfailed_file' then
          returns 'xfailed_file' unchanged. The directory must still exist.

        Raises FileNotFoundError if the directory or the xfailed file does not exist.
        """
        if xfailed_file is None:
            return None

        _directory = os.environ.get("DIRECTORY_XFAILED")
        if _directory is not None:
            logger.info(f"environ[DIRECTORY_XFAILED]: {_directory}")
            directory = pathlib.Path(_directory)
        else:
            directory = DIRECTORY_XFAILED

        if not directory.is_dir():
            raise FileNotFoundError(f"xfailed directory '{directory}' does not exist!")

        filename = directory / xfailed_file
        if not filename.is_file():
            raise FileNotFoundError(f"xfailed file '{filename}' does not exist!")
        return XFailedFile.factory(filename=filename)

    def match(
        self,
        *,
        testgroup: str,
        test_name: str,
        board_variant: str,
        mcu: str,
    ) -> bool:
        if self.xfailed_function is not None:
            return self.xfailed_function(
                XFailedTest(
                    testgroup=testgroup,
                    name=test_name,
                    board_variant=board_variant,
                    mcu=mcu,
                )
            )
        return self.xfailed_list.match(
            testgroup=testgroup,
            test_name=test_name,
            board_variant=board_variant,
        )
