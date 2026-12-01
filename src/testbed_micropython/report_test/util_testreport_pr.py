"""
The data model for the PR report.

Table:
* Rows: The testgroups (testrunspecs). Example: RUN-TESTS_STANDARD
* Columns: The tentacles. Example: 5f2c-RPI_PICO2-RISCV
* Cell: All runs of this testgroup on this tentacle.
  Example: RUN-TESTS_STANDARD@5f2c-RPI_PICO2-RISCV,a and ...,b

See: testbed_micropython_reports/experiments/report_dominate/demoreport_b_dominate.py
"""

from __future__ import annotations

import dataclasses

from .util_baseclasses import Outcome, ResultTestGroup
from .util_html import Icon


@dataclasses.dataclass(frozen=True, slots=True, order=True)
class PrColumn:
    mcu: str
    """
    Example: rp2
    """
    tentacle_variant: str
    """
    Example: 5f2c-RPI_PICO2-RISCV
    """
    board_variant: str = dataclasses.field(compare=False)
    """
    Example: RPI_PICO2-RISCV
    """

    @staticmethod
    def factory(*, testgroup: ResultTestGroup) -> PrColumn:
        return PrColumn(
            mcu=testgroup.tentacle_mcu,
            tentacle_variant=testgroup.tentacle_variant,
            board_variant=testgroup.board_variant,
        )


def _has_failed(testgroup: ResultTestGroup) -> bool:
    return any(o.outcome == Outcome.FAILED for o in testgroup.outcomes)


@dataclasses.dataclass(slots=True)
class PrCell:
    """
    All runs of one testgroup on one tentacle.
    """

    testgroups: list[ResultTestGroup] = dataclasses.field(default_factory=list)

    @property
    def runs(self) -> list[ResultTestGroup]:
        """
        The runs which could be executed and have a valid test outcome.
        """
        return [g for g in self.testgroups if not g.is_error and not g.is_skip]

    @property
    def runs_failed(self) -> list[ResultTestGroup]:
        return [g for g in self.runs if _has_failed(g)]

    @property
    def icon(self) -> Icon:
        """
        RUN_ERROR: No run could be executed, but at least one had an error.
        """
        runs = self.runs
        if len(runs) == 0:
            if any(g.is_error for g in self.testgroups):
                return Icon.RUN_ERROR
            return Icon.SKIPPED
        count_failed = len(self.runs_failed)
        return Icon.factory_test_outcome(
            passed=count_failed < len(runs),
            failed=count_failed > 0,
        )

    @property
    def text(self) -> str:
        """
        Tooltip text. Example: 'flaky: 2 of 3 runs failed'
        """
        icon = self.icon
        if icon == Icon.FLAKY:
            return f"{icon.term()}: {len(self.runs_failed)} of {len(self.runs)} runs failed"
        return icon.term()

    @property
    def log_output(self) -> str | None:
        """
        The logfile of the first failed run, else of the first run,
        else of the first testgroup (for example an error).
        """
        for testgroups in (self.runs_failed, self.runs, self.testgroups):
            if len(testgroups) > 0:
                return testgroups[0].log_output
        return None


@dataclasses.dataclass(slots=True)
class PrRow:
    testgroup: ResultTestGroup
    """
    One of the testgroups of this row: Used for the label and the FUT.
    """
    cells: dict[PrColumn, PrCell] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(slots=True)
class PrTable:
    columns: list[PrColumn]
    """
    Sorted by mcu, then tentacle.
    """
    rows: list[PrRow]
    """
    Sorted by FUT, then testrunspec.
    """

    @property
    def icon(self) -> Icon:
        """
        The icon over all runs of all cells.
        """
        cells = [cell for row in self.rows for cell in row.cells.values()]
        runs = [g for cell in cells for g in cell.runs]
        if len(runs) == 0:
            if any(cell.icon == Icon.RUN_ERROR for cell in cells):
                return Icon.RUN_ERROR
            return Icon.SKIPPED
        count_failed = sum(1 for g in runs if _has_failed(g))
        return Icon.factory_test_outcome(
            passed=count_failed < len(runs),
            failed=count_failed > 0,
        )

    @staticmethod
    def factory(*, testgroups: list[ResultTestGroup]) -> PrTable:
        rows: dict[str, PrRow] = {}
        columns: set[PrColumn] = set()
        for testgroup in testgroups:
            column = PrColumn.factory(testgroup=testgroup)
            columns.add(column)
            row = rows.get(testgroup.testgroup)
            if row is None:
                row = rows[testgroup.testgroup] = PrRow(testgroup=testgroup)
            cell = row.cells.get(column)
            if cell is None:
                cell = row.cells[column] = PrCell()
            cell.testgroups.append(testgroup)

        return PrTable(
            columns=sorted(columns),
            rows=sorted(
                rows.values(),
                key=lambda row: (
                    row.testgroup.required_fut_order,
                    row.testgroup.label_order,
                ),
            ),
        )
