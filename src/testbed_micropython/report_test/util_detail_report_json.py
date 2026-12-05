"""
The data of the detail report: All tests of a testrun in one json.

Used by testbed_micropython_reports/app/templates/octoprobe_detail_report.html.
Contains only what this page needs.

Structure of the json:
{
  "label": "github_selfhosted_testrun_810",
  "url_tests": "https://github.com/micropython/micropython/pull/19824//tests/",
  "icons": {"passed": "✅", "failed": "❌", "flaky": "〜", ...},
  "futs": {"FUT_MCU_ONLY": "mcu", "FUT_EXTMOD_HARDWARE": "hardware", ...},
  "testgroups": [DetailTestgroup, ...],
  "tests": [DetailTest, ...]
}

Example DetailTestgroup:
  {
    "required_fut": "FUT_MCU_ONLY",
    "testgroup": "RUN-TESTS_STANDARD",
    "tentacle_mcu": "rp2",
    "tentacle_serial": "5334",
    "tentacle_tag_variant": "RPI_PICO2-RISCV",
    "tentacle_variant_role": "5334-RPI_PICO2-RISCV",
    "url_testgroup": "https://github.com/micropython/micropython/pull/19824/tests/run-tests.py"
  }

Example DetailTest:
  {"tg": 3, "name": "basics/int_big.py", "outcome": "flaky", "runs": {"a": "failed", "b": "passed"}}
  * 'tg': the index into 'testgroups'.
  * 'runs': the outcome of every testrun.

The link to a test: {url_tests}{name}
  Example: https://github.com/micropython/micropython/pull/19824//tests/test_recursive_cp.sh

The link to the directory of a testrun, relative to the report:
  ./{testgroup}@{tentacle_variant_role},{run}/
  Example: ./RUN-TESTS_STANDARD_VIA_MPY@472b-ESP32_S3_DEVKIT,a/

Origin: testbed_micropython_reports/experiments/report_tabulator/run_0_extract_raw_data.py
"""

from __future__ import annotations

import dataclasses
import json
import pathlib

from testbed_micropython.constants import EnumFut
from testbed_micropython.report_test.util_baseclasses import (
    Outcome,
    ResultContext,
    ResultTestGroup,
)
from testbed_micropython.report_test.util_html import EnumOutcomeIcon
from testbed_micropython.report_test.util_testreport import Data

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
    tentacle_serial: str
    """
    Example: 5334
    The tentacle_variant is '{tentacle_serial}-{tentacle_tag_variant}': 5334-RPI_PICO2-RISCV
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
    url_testgroup: str
    """
    The link to the executable of the testrunspec.
    Example: https://github.com/micropython/micropython/pull/19824/tests/run-natmodtests.py
    Empty if not known.
    """

    @staticmethod
    def run(*, testgroup: ResultTestGroup) -> str:
        """
        'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33,b' -> 'b'
        """
        return testgroup.directory_relative.rpartition(",")[2]

    @staticmethod
    def factory(
        *,
        testgroups: list[ResultTestGroup],
        result_context: ResultContext,
    ) -> DetailTestgroup:
        """
        testgroups: All testruns of the same testgroup on the same tentacle (same 'testid').
        """
        testgroup = testgroups[0]
        serial, sep, tag_variant = testgroup.tentacle_variant.partition("-")
        assert sep == "-", testgroup.tentacle_variant
        return DetailTestgroup(
            required_fut=testgroup.required_fut,
            testgroup=testgroup.testgroup,
            tentacle_mcu=testgroup.tentacle_mcu,
            tentacle_serial=serial,
            tentacle_tag_variant=tag_variant,
            tentacle_variant_role=testgroup.tentacle_variant_role,
            url_testgroup=testgroup.url_testgroup(result_context=result_context) or "",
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
    def icon_outcome(*, outcome: str) -> EnumOutcomeIcon:
        """
        The icon of an outcome. Example: 'failed' -> Icon.FAILED
        """
        if outcome == OUTCOME_ERROR:
            return EnumOutcomeIcon.RUN_ERROR
        if outcome == EnumOutcomeIcon.FLAKY.term:
            return EnumOutcomeIcon.FLAKY
        return EnumOutcomeIcon.factory_test_outcome(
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
            outcome=outcomes.pop()
            if len(outcomes) == 1
            else EnumOutcomeIcon.FLAKY.term,
            runs=dict(sorted(runs.items())),
        )


@dataclasses.dataclass(frozen=True, slots=True)
class DetailReport:
    label: str
    """
    Example: github_selfhosted_testrun_810
    """
    url_tests: str
    """
    The test name appended gives the link to the test.
    Example: https://github.com/micropython/micropython/pull/19824//tests/
    Empty if the tests repository is not known.
    """
    icons: dict[str, str]
    """
    outcome -> icon. Example: {'failed': '❌', 'error': '🔴'}
    """
    futs: dict[str, str]
    """
    required_fut -> text, see EnumFut.text. Example: {'FUT_MCU_ONLY': 'mcu'}
    """
    fut_comments: dict[str, str]
    """
    required_fut -> comment, see EnumFut.comment.
    Example: {'FUT_MCU_ONLY': 'Just testing the mcu'}
    """
    testgroups: list[DetailTestgroup]
    tests: list[DetailTest]

    @staticmethod
    def factory(
        *,
        directory_testresults: pathlib.Path,
        label: str,
        xfail_file: str | None = None,
    ) -> DetailReport:
        """
        directory_testresults: Example: tests/test_report_summary/testdata_testrun_810
        label: Example: github_selfhosted_testrun_810
        """
        assert isinstance(directory_testresults, pathlib.Path)
        data = Data.gather_json_files(
            directory_results=directory_testresults,
            xfail_file=xfail_file,
        )

        # The testruns ('a', 'b', 'c', ...) of a testgroup on a tentacle.
        # Example testid: 'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33'
        testruns: dict[str, list[ResultTestGroup]] = {}
        for testgroup in data.testgroups:
            testruns.setdefault(testgroup.testid, []).append(testgroup)

        testgroups: list[DetailTestgroup] = []
        tests: list[DetailTest] = []
        for tg, testgroups_of_testid in enumerate(testruns.values()):
            testgroups.append(
                DetailTestgroup.factory(
                    testgroups=testgroups_of_testid,
                    result_context=data.result_context,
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
            url_tests=data.result_context.url_test(python_test="") or "",
            icons={
                outcome: DetailTest.icon_outcome(outcome=outcome).icon
                for outcome in sorted(outcomes)
            },
            futs={fut.name: fut.text for fut in EnumFut},
            fut_comments={fut.name: fut.comment for fut in EnumFut},
            testgroups=testgroups,
            tests=tests,
        )

    def json(self, *, indent: int | None = 1) -> str:
        """
        indent=None: The most compact json.
        """
        return json.dumps(dataclasses.asdict(self), indent=indent, ensure_ascii=False)
