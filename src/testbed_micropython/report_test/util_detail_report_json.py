"""
The data of the detail report: All tests of a testrun in one json.

Used by testbed_micropython_reports/app/templates/octoprobe_detail_report.html.
Contains only what this page needs.

Structure of the json:
{
  "label": "github_selfhosted_testrun_810",
  "icons": {"passed": "✅", "failed": "❌", "flaky": "〜", ...},
  "testgroups": [DetailTestgroup, ...],
  "tests": [DetailTest, ...]
}

Example DetailTestgroup:
  {
    "required_fut": "FUT_MCU_ONLY",
    "testgroup": "RUN-TESTS_STANDARD",
    "tentacle_mcu": "rp2",
    "tentacle_variant": "5334-RPI_PICO2-RISCV",
    "tentacle_serial": "5334",
    "tentacle_tag_variant": "RPI_PICO2-RISCV",
    "tentacle_variant_role": "5334-RPI_PICO2-RISCV",
    "has_testresults": true
  }

Example DetailTest:
  {"tg": 3, "name": "basics/int_big.py", "outcome": "flaky", "runs": {"a": "failed", "b": "passed"}}
  * 'tg': the index into 'testgroups'.
  * 'runs': the outcome of every testrun.

The link to the results of a testrun, relative to the report:
  ./{testgroup}@{tentacle_variant_role},{run}/testresults.txt
  Example: ./RUN-TESTS_STANDARD_VIA_MPY@472b-ESP32_S3_DEVKIT,a/testresults.txt
  'logger_20_info.log' instead of 'testresults.txt' if the testrun is an 'error'
  or the testgroup has no 'testresults.txt' (has_testresults=false).

Origin: testbed_micropython_reports/experiments/report_tabulator/run_0_extract_raw_data.py
"""

from __future__ import annotations

import dataclasses
import json
import pathlib

from testbed_micropython.report_test.renderer import ReportRenderer
from testbed_micropython.report_test.util_baseclasses import Outcome, ResultTestGroup
from testbed_micropython.report_test.util_html import Icon

FILENAME_TESTRESULTS = "testresults.txt"

OUTCOME_ERROR = "error"
"""
The outcome of a testgroup which could not be run: It has no test outcomes.
"""


@dataclasses.dataclass(frozen=True, slots=True)
class DetailTestgroup:
    """
    A testgroup on a tentacle, all testruns ('a', 'b', 'c', ...).
    """

    required_fut: str
    testgroup: str
    tentacle_mcu: str
    tentacle_variant: str
    """
    Example: 5334-RPI_PICO2-RISCV
    """
    tentacle_serial: str
    """
    Example: 5334
    """
    tentacle_tag_variant: str
    """
    Example: RPI_PICO2-RISCV
    """
    tentacle_variant_role: str
    """
    Part of the directory name of the testrun.
    Example: 5334-RPI_PICO2-RISCV
    Example multitests: 0c30-ESP32_C3_DEVKIT-instance0
    """
    has_testresults: bool
    """
    The testruns write 'testresults.txt'. Not for example RUN-FLASH_FORMAT.
    Testruns with 'error' are not considered.
    """

    @staticmethod
    def run(*, testgroup: ResultTestGroup) -> str:
        """
        'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33,b' -> 'b'
        """
        return testgroup.directory_relative.rpartition(",")[2]

    @staticmethod
    def factory(
        *, directory_testresults: pathlib.Path, testgroups: list[ResultTestGroup]
    ) -> DetailTestgroup:
        """
        testgroups: All testruns of the same testgroup on the same tentacle (same 'testid').
        """
        testgroup = testgroups[0]
        serial, _, tag_variant = testgroup.tentacle_variant.partition("-")
        return DetailTestgroup(
            required_fut=testgroup.required_fut,
            testgroup=testgroup.testgroup,
            tentacle_mcu=testgroup.tentacle_mcu,
            tentacle_variant=testgroup.tentacle_variant,
            tentacle_serial=serial,
            tentacle_tag_variant=tag_variant,
            tentacle_variant_role=testgroup.tentacle_variant_role,
            has_testresults=any(
                (
                    directory_testresults / g.directory_relative / FILENAME_TESTRESULTS
                ).is_file()
                for g in testgroups
                if not g.is_error
            ),
        )


@dataclasses.dataclass(frozen=True, slots=True)
class DetailTest:
    """
    A test on a tentacle, all testruns ('a', 'b', 'c', ...) merged.
    """

    tg: int
    """
    The index into 'DetailReport.testgroups'.
    """
    name: str
    """
    Example: basics/int_big.py
    Empty if the testgroup has no test outcomes: For example 'error'.
    """
    outcome: str
    """
    The outcome of all testruns, 'flaky' if they differ.
    Example: passed, failed, xfailed, skipped, error, flaky
    """
    runs: dict[str, str]
    """
    testrun -> outcome. Example: {'a': 'failed', 'b': 'passed'}
    """

    @staticmethod
    def icon_outcome(*, outcome: str) -> Icon:
        """
        The icon of an outcome. Example: 'failed' -> Icon.FAILED
        """
        if outcome == OUTCOME_ERROR:
            return Icon.RUN_ERROR
        if outcome == Icon.FLAKY.term():
            return Icon.FLAKY
        return Icon.factory_test_outcome(
            passed=outcome in (Outcome.PASSED, Outcome.XFAILED),
            failed=outcome == Outcome.FAILED,
        )

    @staticmethod
    def outcomes(*, testgroup: ResultTestGroup) -> dict[str, str]:
        """
        test name -> outcome of this testrun.
        A testgroup without outcomes provides one test without name: 'error' or 'skipped'.
        """
        if len(testgroup.outcomes) > 0:
            return {o.name: o.outcome for o in testgroup.outcomes}
        if testgroup.is_error:
            return {"": OUTCOME_ERROR}
        if testgroup.is_skip:
            return {"": Outcome.SKIPPED}
        return {}

    @staticmethod
    def factory(*, tg: int, name: str, runs: dict[str, str]) -> DetailTest:
        outcomes = set(runs.values())
        return DetailTest(
            tg=tg,
            name=name,
            outcome=outcomes.pop() if len(outcomes) == 1 else Icon.FLAKY.term(),
            runs=dict(sorted(runs.items())),
        )


@dataclasses.dataclass(frozen=True, slots=True)
class DetailReport:
    label: str
    """
    Example: github_selfhosted_testrun_810
    """
    icons: dict[str, str]
    """
    outcome -> icon. Example: {'failed': '❌', 'error': '🔴'}
    """
    testgroups: list[DetailTestgroup]
    tests: list[DetailTest]

    @staticmethod
    def factory(
        *,
        directory_testresults: pathlib.Path,
        label: str,
        url_reports: str,
        xfail_file: str | None = None,
    ) -> DetailReport:
        """
        directory_testresults: Example: tests/test_report_summary/testdata_testrun_810
        label: Example: github_selfhosted_testrun_810
        url_reports: Example: https://reports.octoprobe.org
        """
        assert isinstance(directory_testresults, pathlib.Path)
        renderer = ReportRenderer(
            directory_results=directory_testresults,
            label=label,
            url_reports=url_reports,
            xfail_file=xfail_file,
        )

        # The testruns ('a', 'b', 'c', ...) of a testgroup on a tentacle.
        # Example testid: 'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33'
        testruns: dict[str, list[ResultTestGroup]] = {}
        for testgroup in renderer.data.testgroups:
            testruns.setdefault(testgroup.testid, []).append(testgroup)

        testgroups: list[DetailTestgroup] = []
        tests: list[DetailTest] = []
        for tg, testgroups_of_testid in enumerate(testruns.values()):
            testgroups.append(
                DetailTestgroup.factory(
                    directory_testresults=directory_testresults,
                    testgroups=testgroups_of_testid,
                )
            )
            # test name -> testrun -> outcome
            runs: dict[str, dict[str, str]] = {}
            for testgroup in testgroups_of_testid:
                run = DetailTestgroup.run(testgroup=testgroup)
                for name, outcome in DetailTest.outcomes(testgroup=testgroup).items():
                    runs.setdefault(name, {})[run] = outcome
            tests.extend(
                DetailTest.factory(tg=tg, name=name, runs=runs_of_test)
                for name, runs_of_test in runs.items()
            )

        outcomes = {test.outcome for test in tests} | {
            outcome for test in tests for outcome in test.runs.values()
        }
        return DetailReport(
            label=label,
            icons={
                outcome: DetailTest.icon_outcome(outcome=outcome).icon()
                for outcome in sorted(outcomes)
            },
            testgroups=testgroups,
            tests=tests,
        )

    def json(self, *, indent: int | None = 1) -> str:
        """
        indent=None: The most compact json.
        """
        return json.dumps(dataclasses.asdict(self), indent=indent, ensure_ascii=False)
