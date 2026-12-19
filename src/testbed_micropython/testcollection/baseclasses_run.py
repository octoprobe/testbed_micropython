"""
Classes required to describe the tests to be run.
"""

from __future__ import annotations

import dataclasses
import pathlib
import time
import typing
from collections.abc import Iterator

from ..tentacle_spec import TentacleMicropython
from .baseclasses_spec import ConnectedTentacles
from .testrun_specs import TestRun, TestRunSpec

FILENAME_DEBUG_PROGRESS = "debug_progress.txt"


@dataclasses.dataclass(frozen=True, slots=True)
class Progress:
    tests_total_count: int
    tests_todo_count: int

    @property
    def text(self) -> str:
        """
        Example: '48(192)'
          48: remaining tests
          192: total tests
        """
        return f"{self.tests_todo_count}({self.tests_total_count})"

    def get_text_detailed(
        self,
        *,
        directory_results: pathlib.Path,
        duration_s: float,
    ) -> str:
        """
        Example: '48(192), 12min remaining'
          48: remaining tests
          192: total tests
          12min: estimated remaining time

        duration_s: Time since the testrun was started.
        """
        assert isinstance(directory_results, pathlib.Path)
        assert isinstance(duration_s, float)

        tests_todo_count = self.tests_todo_count
        tests_done_count = self.tests_total_count - tests_todo_count
        msg = self.text
        if tests_done_count > 0:
            duration_per_test_s = duration_s / tests_done_count
            duration_todo_s = tests_todo_count * duration_per_test_s
            msg += f", {duration_todo_s / 60.0:0.0f}min remaining"

        def append_progress_file() -> None:
            """
            Appends a line to 'directory_results/debug_progress.txt'.
            Example: '2026-12-18_14-05-33<tab>1438.9<tab>192<tab>48<tab>48(192), 12min remaining'
            """
            timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
            line = f"{timestamp}\t{duration_s:0.1f}\t{self.tests_total_count}\t{tests_todo_count}\t{msg}\n"
            with (directory_results / FILENAME_DEBUG_PROGRESS).open("a") as f:
                f.write(line)

        if True:
            append_progress_file()
        return msg


class TestRunSpecs(list[TestRunSpec]):
    def generate(
        self,
        available_tentacles: typing.Sequence[TentacleMicropython],
        firmwares_built: set[str] | None,
        flash_skip: bool,
        tentacle_reference: TentacleMicropython | None,
    ) -> Iterator[TestRun]:
        assert isinstance(available_tentacles, list)

        for testrun_spec in self:
            applicable_tentacles = [
                x
                for x in available_tentacles
                if testrun_spec.required_fut in x.tentacle_spec.futs
            ]
            yield from testrun_spec.generate(
                available_tentacles=applicable_tentacles,
                firmwares_built=firmwares_built,
                flash_skip=flash_skip,
                tentacle_reference=tentacle_reference,
            )

    @property
    def tests_todo_count(self) -> int:
        return sum(testrun_spec.tests_todo for testrun_spec in self)

    @property
    def tests_total_count(self) -> int:
        return sum(testrun_spec.tsvs_total_count for testrun_spec in self)

    def get_progress(self) -> Progress:
        """
        The method has the correct counters just after a test has finished.
        """
        return Progress(
            tests_total_count=self.tests_total_count,
            tests_todo_count=self.tests_todo_count,
        )

    def requires_reference_tentacle(self, tentacles: list[TentacleMicropython]) -> bool:
        """
        Returns True if at least one test requires the reference tentacle
        """
        assert isinstance(tentacles, list)
        for tentacle in tentacles:
            assert isinstance(tentacle, TentacleMicropython)

        for testrun_spec in self:
            if testrun_spec.requires_reference_tentacle:
                for tentacle in tentacles:
                    if testrun_spec.required_fut in tentacle.tentacle_spec.futs:
                        return True

        return False

    def assign_tentacles(self, tentacles: ConnectedTentacles, flash_skip: bool) -> None:
        for testrun_spec in self:
            testrun_spec.assign_tentacles(
                tentacles=tentacles,
                flash_skip=flash_skip,
            )

        self.sort()

    def pytest_print(self, indent: int, file: typing.TextIO) -> None:
        for testrunspec in sorted(self):
            print(
                indent * "  "
                + f"testrunspec['{testrunspec.label}'] tests_todo={testrunspec.tests_todo}",
                file=file,
            )
            testrunspec.pytest_print(indent + 1, file=file)

    def contains_test_with_label(self, label: str) -> bool:
        for testrun_specs in self:
            if testrun_specs.label == label:
                return True
        return False
