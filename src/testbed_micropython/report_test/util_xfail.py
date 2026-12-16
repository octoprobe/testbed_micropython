from __future__ import annotations

import dataclasses
import json
import pathlib

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_XFAIL = DIRECTORY_OF_THIS_FILE
"""
The directory of the xfail files, for example 'xfail_master_478.json'.
'mptest report --xfail=xfail_master_478.json' selects one of them.
"""


def filename_xfail(*, xfail_file: str) -> pathlib.Path:
    """
    xfail_file: A filename in DIRECTORY_XFAIL, example: 'xfail_master_478.json'.
      Or a path: the tests use their own xfail file, example: 'tests/test_report_summary/xfail_master_42.json'.
    """
    # An absolute path replaces 'DIRECTORY_XFAIL'.
    return DIRECTORY_XFAIL / xfail_file


class XFailGroup(dict[str, set[str]]):
    def add(self, board_variant: str, test_name: str) -> None:
        names = self.get(test_name, set())
        names.add(board_variant)
        self[test_name] = names

    @property
    def to_dict(self) -> dict[str, list[str]]:
        return {k: sorted(v) for k, v in self.items()}

    @staticmethod
    def from_dict(dict_group: dict[str, list[str]]) -> XFailGroup:
        return XFailGroup({k: set(v) for k, v in dict_group.items()})


class XFailList(dict[str, XFailGroup]):
    def get_group(self, testgroup: str) -> XFailGroup:
        g = self.get(testgroup, None)
        if g is None:
            g = XFailGroup()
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
    def from_dict(dict_report: dict[str, dict[str, list[str]]]) -> XFailList:
        return XFailList({k: XFailGroup.from_dict(v) for k, v in dict_report.items()})

    @staticmethod
    def factory(filename: pathlib.Path) -> XFailList:
        with filename.open("r") as f:
            dict_report = json.load(fp=f)
            return XFailList.from_dict(dict_report)


@dataclasses.dataclass(slots=True)
class XFailFile:
    filename: pathlib.Path
    xfail_list: XFailList

    @staticmethod
    def factory(filename: pathlib.Path) -> XFailFile:
        return XFailFile(
            filename=filename,
            xfail_list=XFailList.factory(filename=filename),
        )

    @staticmethod
    def factory_template(*, xfail_file: str | None) -> XFailFile | None:
        """
        xfail_file: see filename_xfail().
        """
        if xfail_file is None:
            return None
        return XFailFile.factory(filename=filename_xfail(xfail_file=xfail_file))

    def match(self, *, testgroup: str, test_name: str, board_variant: str) -> bool:
        return self.xfail_list.match(
            testgroup=testgroup,
            test_name=test_name,
            board_variant=board_variant,
        )
