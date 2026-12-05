"""
The data model for the PR report.

Table:
* Rows: The tentacles. Example: 5f2c-RPI_PICO2-RISCV
* Columns: The FUTs. Example: FUT_MCU_ONLY
* Cell: All runs of all testgroups of this FUT on this tentacle.
  Example: RUN-TESTS_STANDARD@5f2c-RPI_PICO2-RISCV,a and ...,b
  and RUN-NATMODTESTS@5f2c-RPI_PICO2-RISCV,a

See: testbed_micropython_reports/experiments/report_dominate/demoreport_b_dominate.py
"""

from __future__ import annotations

import dataclasses

from ..constants import EnumFut
from .util_baseclasses import AggregateOutcome, Outcome, ResultTestGroup


@dataclasses.dataclass(frozen=True, slots=True, order=True)
class PrTentacle:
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
    def factory(*, testgroup: ResultTestGroup) -> PrTentacle:
        return PrTentacle(
            mcu=testgroup.tentacle_mcu,
            tentacle_variant=testgroup.tentacle_variant,
            board_variant=testgroup.board_variant,
        )


def _icon(*, testgroups: list[ResultTestGroup]) -> Outcome:
    """
    The testruns of a test are merged, then all tests are aggregated.
    """
    return AggregateOutcome.factory_merged(
        outcomes=(o for g in testgroups for o in g.outcome_icons)
    )


def _has_failed(testgroup: ResultTestGroup) -> bool:
    return any(o.outcome == Outcome.FAILED for o in testgroup.outcomes)


@dataclasses.dataclass(slots=True)
class PrCell:
    """
    All runs of all testgroups of one FUT on one tentacle.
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
    def by_testgroup(self) -> dict[str, PrCell]:
        """
        The runs of this cell split by testgroup.
        Key: The testgroup. Example: RUN-TESTS_STANDARD
        """
        by_testgroup: dict[str, PrCell] = {}
        for testgroup in sorted(self.testgroups, key=lambda g: g.label_order):
            by_testgroup.setdefault(testgroup.testgroup, PrCell()).testgroups.append(
                testgroup
            )
        return by_testgroup

    @property
    def icon(self) -> Outcome:
        """
        The testruns of a test are merged, then all tests are aggregated.
        """
        return _icon(testgroups=self.testgroups)

    @property
    def text_outcome(self) -> str:
        """
        Example: 'flaky: 2 of 3 runs failed'
        """
        icon = self.icon
        if icon == Outcome.FLAKY:
            return (
                f"{icon.term}: {len(self.runs_failed)} of {len(self.runs)} runs failed"
            )
        return icon.term

    @property
    def text(self) -> str:
        """
        Tooltip text: The outcome of every testgroup.
        Example:
          RUN-TESTS_STANDARD: flaky: 1 of 2 runs failed
          RUN-NATMODTESTS: passed
        """
        return "\n".join(
            f"{name}: {cell.text_outcome}" for name, cell in self.by_testgroup.items()
        )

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
class PrFut:
    fut: str
    """
    Example: FUT_MCU_ONLY
    Empty if the testgroup is unknown.
    """
    fut_order: int

    @property
    def text(self) -> str:
        """
        The column header. Example: 'mcu' for FUT_MCU_ONLY
        """
        try:
            return EnumFut.factory(self.fut).text
        except KeyError:
            return self.fut

    cells: dict[PrTentacle, PrCell] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(slots=True)
class PrTable:
    tentacles: list[PrTentacle]
    """
    The rows. Sorted by mcu, then tentacle.
    """
    futs: list[PrFut]
    """
    The columns. Sorted by FUT.
    """

    @property
    def icon(self) -> Outcome:
        """
        The icon over all runs of all cells.
        """
        return _icon(
            testgroups=[
                g
                for fut in self.futs
                for cell in fut.cells.values()
                for g in cell.testgroups
            ]
        )

    @staticmethod
    def factory(*, testgroups: list[ResultTestGroup]) -> PrTable:
        futs: dict[str, PrFut] = {}
        tentacles: set[PrTentacle] = set()
        for testgroup in testgroups:
            tentacle = PrTentacle.factory(testgroup=testgroup)
            tentacles.add(tentacle)
            fut = futs.get(testgroup.required_fut)
            if fut is None:
                fut = futs[testgroup.required_fut] = PrFut(
                    fut=testgroup.required_fut,
                    fut_order=testgroup.required_fut_order,
                )
            cell = fut.cells.get(tentacle)
            if cell is None:
                cell = fut.cells[tentacle] = PrCell()
            cell.testgroups.append(testgroup)

        return PrTable(
            tentacles=sorted(tentacles),
            futs=sorted(futs.values(), key=lambda fut: fut.fut_order),
        )
