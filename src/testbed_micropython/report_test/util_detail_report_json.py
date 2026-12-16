"""
The data of the detail report: All tests of a testrun in one json.

Used by testbed_micropython_reports/app/templates/octoprobe_detail_report.html.
Contains only what this page needs.

Structure of the json:
{
  "label": "github_selfhosted_testrun_810",
  "url_tests": "https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/",
  "icons": {"passed": "✅", "failed": "❌", "flaky": "✅†", ...},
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
    "url_testgroup": "https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/run-tests.py"
  }

Example DetailTest:
  {"tg": 3, "name": "basics/int_big.py", "outcome": "xfailed", "runs": {"a": "failed", "b": "passed"}}
  * 'tg': the index into 'testgroups'.
  * 'outcome': 'xfailed' instead of 'failed' or 'flaky' if the test is listed in the xfailed file.
  * 'runs': the outcome of every testrun, never changed by the xfailed file.

The link to a test: {url_tests}{name}
  Example: https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/test_recursive_cp.sh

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
from testbed_micropython.report_test import util_xfailed
from testbed_micropython.report_test.util_baseclasses import (
    MergedOutcome,
    Outcome,
    ResultContext,
    ResultTestGroup,
)
from testbed_micropython.report_test.util_testreport import Data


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
    Example: https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/run-natmodtests.py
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
    outcome: Outcome
    """
    The outcome of all testruns, 'flaky' if they differ.
    'xfailed' instead of 'failed' or 'flaky' if the test is listed in the xfailed file.
    Example: passed, failed, xfailed, skipped, error, flaky
    """
    runs: dict[str, Outcome]
    """
    testrun -> outcome. Example: {'a': 'failed', 'b': 'passed'}
    Never changed by the xfailed file.
    """

    @staticmethod
    def factory(
        *,
        tg: int,
        name: str,
        xfailed: bool,
        runs: dict[str, Outcome],
    ) -> DetailTest:
        """
        xfailed: True if the test is listed in the xfailed file.
        """
        merged = MergedOutcome(list(runs.values()))
        assert merged.outcome is not None
        outcome = merged.outcome
        if xfailed and outcome in (Outcome.FAILED, Outcome.FLAKY):
            # 'runs' stay unchanged: the detail report may show the outcome without xfailed.
            outcome = Outcome.XFAILED
        return DetailTest(
            tg=tg,
            name=name,
            outcome=outcome,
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
    Example: https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/
    Empty if the tests repository is not known.
    """
    icons: dict[Outcome, str]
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
        xfailed_file: str | None = None,
    ) -> DetailReport:
        """
        directory_testresults: Example: tests/test_report_summary/reports/selfhosted_testrun_810
        label: Example: github_selfhosted_testrun_810
        xfailed_file: see util_xfailed.filename_xfailed().
          The outcome 'failed' or 'flaky' of the tests listed becomes 'xfailed'.
          'runs' are not changed.
        """
        assert isinstance(directory_testresults, pathlib.Path)
        # 'runs' stay unchanged: the xfailed file is not applied, see DetailTest.factory().
        data = Data.gather_json_files(
            directory_results=directory_testresults,
            xfailed_file=None,
        )
        xfailed = util_xfailed.XFailedFile.factory_template(xfailed_file=xfailed_file)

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
            runs: dict[str, dict[str, Outcome]] = {}
            for testgroup in testgroups_of_testid:
                run = DetailTestgroup.run(testgroup=testgroup)
                for name, outcome in testgroup.test_outcomes.items():
                    runs.setdefault(name, {})[run] = outcome
            testgroup = testgroups_of_testid[0]
            tests.extend(
                # TODO(hans): Why this complexity?
                DetailTest.factory(
                    tg=tg,
                    name=name,
                    xfailed=xfailed is not None
                    and xfailed.match(
                        testgroup=testgroup.testgroup,
                        test_name=name,
                        board_variant=testgroup.board_variant,
                    ),
                    runs=runs_of_test,
                )
                for name, runs_of_test in runs.items()
            )

        return DetailReport(
            label=label,
            url_tests=data.result_context.url_test(python_test="") or "",
            # All outcomes: the detail report may change the outcomes, see 'xfailed'.
            icons={outcome: outcome.icon for outcome in sorted(Outcome)},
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
