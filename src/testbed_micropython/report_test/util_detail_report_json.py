"""
Collect all testresults of a testrun into one big json structure: The data of the detail report.

Origin: testbed_micropython_reports/experiments/report_tabulator/run_0_extract_raw_data.py

The json files are loaded using the dataclasses of the report renderer
(testbed_micropython.report_test) and all fields AND properties of these
dataclasses are written out: The goal is to have as much info as possible.

Structure of the json:
{
  "context":    ResultContext (context.json) - all fields and properties
  "summary":    [DataSummaryLine, ...] - the 'Summary' table of the report
  "testgroups": [ResultTestGroup, ...] - all fields and properties, without the outcomes
  "outcomes":   [row, ...] - one flat row per test outcome and testrun ('a', 'b', 'c', ...)
  "tests":      [row, ...] - one flat row per test and tentacle, the testruns merged.
                             This is the tabulator data.
}

A row in 'tests':
  * Contains the 'outcomes' fields which are equal for all testruns of a test.
  * 'outcome': the common outcome of all testruns, 'flaky' if they differ.
  * 'runs_html': per testrun a link to its log, for example
       <a href="...,a/logger_20_info.log">a❌</a> <a href="...,b/logger_20_info.log">b✅</a>
"""

from __future__ import annotations

import dataclasses
import datetime
import enum
import pathlib
import typing

from dominate import tags

from testbed_micropython.report_test.renderer import ReportRenderer
from testbed_micropython.report_test.util_baseclasses import (
    Outcome,
    ResultTestGroup,
    ResultTestOutcome,
)
from testbed_micropython.report_test.util_html import Icon
from testbed_micropython.report_test.util_testreport_by_test import (
    OutcomesForOneTest,
    TestOutcome,
    icon_test_outcome,
)

JsonDict = dict[str, typing.Any]

MAX_DEPTH = 3


def _property_names(obj: typing.Any) -> list[str]:
    names: list[str] = []
    for cls in type(obj).__mro__:
        for name, value in vars(cls).items():
            if isinstance(value, property) and name not in names:
                names.append(name)
    return names


def dump(
    obj: typing.Any, exclude: typing.Iterable[str] = (), depth: int = 0
) -> JsonDict:
    """
    Return all dataclass fields and all properties of 'obj'.
    """
    assert dataclasses.is_dataclass(obj)
    exclude = set(exclude)
    result: dict[str, typing.Any] = {}
    names = [f.name for f in dataclasses.fields(obj)] + _property_names(obj)
    for name in names:
        if name in exclude or name.startswith("_"):
            continue
        try:
            value = getattr(obj, name)
        except Exception as e:  # noqa: BLE001
            result[name] = f"ERROR: {e!r}"
            continue
        result[name] = to_json(value, depth=depth + 1)
    return result


def to_json(value: typing.Any, depth: int = 0) -> typing.Any:
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if isinstance(value, enum.StrEnum):
        return str(value)
    if isinstance(value, enum.Enum):
        if dataclasses.is_dataclass(value.value):
            # Example: Icon
            return {"name": value.name, **to_json(value.value, depth=depth)}
        return value.name
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, tags.html_tag):
        return value.render(pretty=False)
    if isinstance(value, type):
        return value.__name__
    if depth > MAX_DEPTH:
        return str(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, list):
        return dump(value, depth=depth)
    if isinstance(value, dict):
        return {str(k): to_json(v, depth=depth + 1) for k, v in value.items()}
    if isinstance(value, list | tuple | set):
        return [to_json(v, depth=depth + 1) for v in value]
    return str(value)


def icon_outcome(outcome: str) -> Icon:
    """
    The icon of one single test outcome.
    'error' is used for testgroups which could not be run.
    """
    if outcome == "error":
        return Icon.RUN_ERROR
    return Icon.factory_test_outcome(
        passed=outcome in (Outcome.PASSED, Outcome.XFAILED),
        failed=outcome == Outcome.FAILED,
    )


def icon_run(testgroup: ResultTestGroup) -> Icon:
    return Icon.RUN_ERROR if testgroup.is_error else Icon.RUN_SUCCESS


def dump_testgroup(renderer: ReportRenderer, testgroup: ResultTestGroup) -> JsonDict:
    result_context = renderer.data.result_context
    d = dump(
        testgroup,
        exclude=("outcomes", "results_failed", "results_skipped", "results_success"),
    )
    d["count_outcomes"] = len(testgroup.outcomes)
    d["count_failed"] = len(testgroup.results_failed)
    d["count_skipped"] = len(testgroup.results_skipped)
    d["count_passed"] = len(testgroup.results_success)
    d["count_xfailed"] = sum(
        1 for o in testgroup.outcomes if o.outcome == Outcome.XFAILED
    )
    # 'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33,b' -> 'b'
    d["run"] = testgroup.directory_relative.rpartition(",")[2]
    d["run_icon"] = to_json(icon_run(testgroup))
    # 'tentacle_variant': '5334-RPI_PICO2-RISCV' -> '5334', 'RPI_PICO2-RISCV'
    serial, _, tag_variant = d["tentacle_variant"].partition("-")
    d.setdefault("tentacle_serial", serial)
    d.setdefault("tentacle_tag_variant", tag_variant)
    d["log_output_url"] = renderer._fix_links(testgroup.log_output)
    d["testgroup_html"] = to_json(testgroup.testgroup_html(result_context))
    return d


def tests_from_outcomes(outcomes: list[JsonDict]) -> list[JsonDict]:
    """
    Merge the outcomes of the testruns ('a', 'b', 'c', ...) of a test into one row.
    """
    # 'tg_testid' does not contain the testrun:
    # 'RUN-TESTS_STANDARD@3c2a-ARDUINO_NANO_33'
    groups: dict[tuple[str, str], list[JsonDict]] = {}
    for outcome in outcomes:
        key = (outcome["tg_testid"], outcome["name"])
        groups.setdefault(key, []).append(outcome)

    # Fields which differ between the testruns of at least one test,
    # for example 'tg_run', 'tg_log_output_url', 'outcome', 'id'.
    # They are dropped in all rows, so that all rows have the same fields.
    fields_per_run = {
        k
        for runs in groups.values()
        for k in runs[0]
        if any(run.get(k) != runs[0][k] for run in runs[1:])
    }
    fields_per_run.update(("tg_run", "id"))

    tests: list[JsonDict] = []
    for runs in groups.values():
        runs = sorted(runs, key=lambda run: run["tg_run"])
        row = {k: v for k, v in runs[0].items() if k not in fields_per_run}
        outcomes_of_runs = {run["outcome"] for run in runs}
        if len(outcomes_of_runs) == 1:
            row["outcome"] = runs[0]["outcome"]
            row["outcome_icon"] = runs[0]["outcome_icon"]
        else:
            row["outcome"] = Icon.FLAKY.term()
            row["outcome_icon"] = to_json(Icon.FLAKY)
        row["runs"] = " ".join(run["tg_run"] for run in runs)
        row["runs_html"] = " ".join(
            tags.a(
                f"{run['tg_run']}{run['outcome_icon']['icon']}",
                href=run["tg_log_output_url"],
                title=f"{run['tg_run']}: {run['outcome']}",
                target="_blank",
                rel="noopener",
            ).render(pretty=False)
            for run in runs
        )
        tests.append(row)

    for i, row in enumerate(tests):
        row["id"] = i
    return tests


def get_json(
    *,
    directory_testresults: pathlib.Path,
    label: str,
    url_reports: str,
    xfail_file: str | None = None,
) -> dict[str, typing.Any]:
    """
    directory_testresults: Example: tests/test_report_summary/testdata_testrun_810
    label: Example: github_selfhosted_testrun_810
    url_reports: Example: https://reports.octoprobe.org

    Returns the json structure as described in the module docstring.
    """
    assert isinstance(directory_testresults, pathlib.Path)
    renderer = ReportRenderer(
        directory_results=directory_testresults,
        label=label,
        url_reports=url_reports,
        xfail_file=xfail_file,
    )
    data = renderer.data
    result_context = data.result_context

    # Group the outcomes by test and by tentacle - as in the summary report.
    summary_by_test = data.summary_by_test(only_failures=False)
    dict_outcome: dict[int, tuple[OutcomesForOneTest, TestOutcome]] = {}
    for group in summary_by_test:
        for outcomes_for_one_test in group:
            for test_outcome in outcomes_for_one_test:
                dict_outcome[id(test_outcome.test_outcome)] = (
                    outcomes_for_one_test,
                    test_outcome,
                )

    testgroups = [dump_testgroup(renderer, tg) for tg in data.testgroups]

    # Flat testgroup columns for the outcome rows: Skip the nested ones.
    testgroup_columns = [
        {k: v for k, v in tg.items() if not isinstance(v, dict | list)}
        for tg in testgroups
    ]

    def outcome_row(
        idx_testgroup: int,
        testgroup: ResultTestGroup,
        outcome: ResultTestOutcome,
    ) -> JsonDict:
        row: dict[str, typing.Any] = {
            **{f"tg_{k}": v for k, v in testgroup_columns[idx_testgroup].items()},
            "tg_idx": idx_testgroup,
            **dump(outcome),
        }
        row["outcome_icon"] = to_json(icon_outcome(outcome.outcome))
        row["run_icon"] = to_json(icon_run(testgroup))
        if outcome.outcome in tuple(Outcome):
            row["outcome_short"] = Outcome(outcome.outcome).short
        row["name_html"] = to_json(
            testgroup.test_filename_link(result_context, python_test=outcome.name)
        )
        row["xfail_files"] = data.xfail_files.get_filelist(
            testgroup=testgroup.testgroup,
            test_name=outcome.name,
            board_variant=testgroup.board_variant,
        )

        entry = dict_outcome.get(id(outcome))
        if entry is not None:
            outcomes_for_one_test, test_outcome = entry
            # This test on all tentacles and all runs
            row["test_icon"] = to_json(outcomes_for_one_test.icon)
            row["test_has_failed"] = outcomes_for_one_test.has_failed
            row["test_count_outcomes"] = len(outcomes_for_one_test)
            # This test on this tentacle, all runs (a, b, c)
            cell = sorted(
                (
                    o
                    for o in outcomes_for_one_test
                    if o.tentacle_role == test_outcome.tentacle_role
                ),
                key=lambda o: o.testgroup.testid,
            )
            row["cell_tentacle_role"] = test_outcome.tentacle_role
            row["cell_icon"] = to_json(icon_test_outcome(outcomes=cell))
            row["cell_outcomes"] = " ".join(
                Outcome(o.test_outcome.outcome).short for o in cell
            )
            row["cell_runs"] = " ".join(
                o.testgroup.directory_relative.rpartition(",")[2] for o in cell
            )
        return row

    rows: list[JsonDict] = []
    for idx_testgroup, testgroup in enumerate(data.testgroups):
        outcomes = list(testgroup.outcomes)
        if len(outcomes) == 0:
            # No outcomes: Provide one row with the error or skip message
            if testgroup.is_error:
                outcomes = [
                    ResultTestOutcome(
                        name="", outcome="error", text=testgroup.msg_error
                    )
                ]
            elif testgroup.is_skip:
                outcomes = [
                    ResultTestOutcome(
                        name="", outcome="skipped", text=testgroup.msg_skipped
                    )
                ]
        for outcome in outcomes:
            rows.append(outcome_row(idx_testgroup, testgroup, outcome))

    for i, row in enumerate(rows):
        row["id"] = i

    tests = tests_from_outcomes(rows)

    summary = [
        {
            **dump(line, exclude=("testgroup",)),
            "testgroup": line.testgroup.testgroup if line.testgroup else None,
        }
        for line in data.summary
    ]

    return {
        "context": {
            **dump(result_context),
            "label": label,
            "url_reports": url_reports,
            "ports": data.ports,
            "tests_total": data.tests_total,
            "duration_per_test_text": data.duration_per_test_text,
        },
        "summary": summary,
        "testgroups": testgroups,
        "outcomes": rows,
        "tests": tests,
    }
