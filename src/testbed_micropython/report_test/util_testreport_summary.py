from __future__ import annotations

import dataclasses

from .util_baseclasses import (
    AggregateOutcome,
    Outcome,
    ResultContext,
    ResultTestGroup,
)


@dataclasses.dataclass(slots=True)
class DataSummaryLine:
    label: str
    testgroup: ResultTestGroup | None = None
    """
    None for the 'Total' line.
    """
    testgroups: list[ResultTestGroup] = dataclasses.field(default_factory=list)
    """
    All testgroups (including all testruns) of this line.
    """
    label_order: str = ""
    group_label: str = ""
    group_run: int = 0
    group_skipped: int = 0
    group_error: int = 0
    tests_skipped: int = 0
    tests_passed: int = 0
    tests_failed: int = 0
    tests_xfailed: int = 0

    @property
    def icon(self) -> Outcome:
        """
        The testruns of a test are merged, then all tests are aggregated.
        """
        return AggregateOutcome.factory_merged(
            outcomes=(o for g in self.testgroups for o in g.outcome_icons)
        )

    @staticmethod
    def factory_summary_lines(
        result_context: ResultContext,
        testgroups: list[ResultTestGroup],
    ) -> list[DataSummaryLine]:
        dict_summary: dict[str, DataSummaryLine] = {}
        for testgroup in testgroups:
            line = dict_summary.get(testgroup.testgroup, None)
            if line is None:
                line = DataSummaryLine(
                    label=testgroup.testgroup,
                    testgroup=testgroup,
                    group_label=testgroup.testgroup,
                    label_order=testgroup.label_order,
                )
                dict_summary[testgroup.testgroup] = line
            assert isinstance(line, DataSummaryLine)
            line.testgroups.append(testgroup)

            if testgroup.is_skip:
                line.group_skipped += 1
                continue
            if testgroup.is_error:
                line.group_error += 1
                continue
            line.group_run += 1

            for result in testgroup.outcomes:
                if result.outcome == Outcome.FAILED:
                    line.tests_failed += 1
                    continue
                if result.outcome == Outcome.SKIPPED:
                    line.tests_skipped += 1
                    continue
                if result.outcome == Outcome.XFAILED:
                    line.tests_xfailed += 1
                    continue
                assert result.outcome == Outcome.PASSED
                line.tests_passed += 1

        # Sort by FUT, then by testrunspec
        lines = sorted(
            dict_summary.values(),
            key=lambda line: (
                (line.testgroup.required_fut_order, line.label_order)
                if line.testgroup is not None
                else (0, line.label_order)
            ),
        )

        total_line = DataSummaryLine(label="Total")
        for line in lines:
            total_line.testgroups.extend(line.testgroups)
            total_line.group_error += line.group_error
            total_line.group_skipped += line.group_skipped
            total_line.group_run += line.group_run
            total_line.tests_failed += line.tests_failed
            total_line.tests_xfailed += line.tests_xfailed
            total_line.tests_skipped += line.tests_skipped
            total_line.tests_passed += line.tests_passed
        lines.append(total_line)

        return lines
