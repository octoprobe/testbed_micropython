from __future__ import annotations

import dataclasses
import json
import pathlib

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_XFAILED = DIRECTORY_OF_THIS_FILE
"""
The directory of the xfailed files, for example 'xfailed_master_478.json'.
'mptest report --xfailed=xfailed_master_478.json' selects one of them.
"""


def filename_xfailed(*, xfailed_file: str) -> pathlib.Path:
    """
    xfailed_file: A filename in DIRECTORY_XFAILED, example: 'xfailed_master_478.json'.
      Or a path: the tests use their own xfailed file, example: 'tests/test_report_summary/xfailed_master_42.json'.
    """
    # An absolute path replaces 'DIRECTORY_XFAILED'.
    return DIRECTORY_XFAILED / xfailed_file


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


@dataclasses.dataclass(slots=True)
class XFailedFile:
    filename: pathlib.Path
    xfailed_list: XFailedList

    @staticmethod
    def factory(filename: pathlib.Path) -> XFailedFile:
        return XFailedFile(
            filename=filename,
            xfailed_list=XFailedList.factory(filename=filename),
        )

    @staticmethod
    def factory_template(*, xfailed_file: str | None) -> XFailedFile | None:
        """
        xfailed_file: see filename_xfailed().
        """
        if xfailed_file is None:
            return None
        return XFailedFile.factory(filename=filename_xfailed(xfailed_file=xfailed_file))

    def match(self, *, testgroup: str, test_name: str, board_variant: str) -> bool:
        return self.xfailed_list.match(
            testgroup=testgroup,
            test_name=test_name,
            board_variant=board_variant,
        )
