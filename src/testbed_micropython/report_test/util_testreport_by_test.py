"""
        for group in self.groups:
            print(group.testgroup_name)
            for outcomes_for_one_test in group:

New:
class TentacleColumn
  name
  list_tentacles


list_columns
outcomes_for_one_test
"""

from __future__ import annotations

import dataclasses
import logging
import typing

from dominate import tags
from octoprobe import util_constants

from . import util_xfail
from .util_baseclasses import (
    AggregateOutcome,
    Outcome,
    ResultContext,
    ResultTestGroup,
    ResultTestOutcome,
)
from .util_constants import anchor_testrunspec
from .util_html import link

logger = logging.getLogger(__name__)


def count_failed(*, outcomes: typing.Iterable[TestOutcome]) -> int:
    return sum(1 for o in outcomes if o.test_outcome.outcome == Outcome.FAILED)


def icon_test_outcome(*, outcomes: typing.Iterable[TestOutcome]) -> Outcome:
    """
    The testruns of a test are merged, then all tests are aggregated.
    """
    return AggregateOutcome.factory_merged(
        outcomes=(
            (
                (outcome.testgroup.testid, outcome.test_outcome.name),
                Outcome(outcome.test_outcome.outcome),
            )
            for outcome in outcomes
        )
    )


@dataclasses.dataclass(repr=True, slots=True)
class TestOutcome:
    tentacle_role: str
    """
    Example: 3c2a-ARDUINO_NANO_33-second
    """
    test_outcome: ResultTestOutcome
    testgroup: ResultTestGroup

    def __post_init__(self) -> None:
        pass

    @property
    def logfile_text(self) -> str:
        return f"{self.test_outcome.outcome}({self.testgroup.log_output})"


@dataclasses.dataclass(repr=True, slots=True)
class OutcomesForOneTest(list[TestOutcome]):
    testgroup: ResultTestGroup
    test_name: str
    """
    Example: basics/0prelim.py
    """

    def test_name_link(self, result_context: ResultContext) -> tags.a | str:
        return self.testgroup.test_filename_link(
            result_context=result_context,
            python_test=self.test_name,
        )

    def outcome_cell(
        self,
        outcome_column: OutcomeColumn,
        fix_links: typing.Callable[[str], str],
        xfail_file: util_xfail.XFailFile | None,
    ) -> tags.td:
        """
        xfail_file: If the test is listed, its filename is added to the cell.
        """
        assert isinstance(outcome_column, OutcomeColumn)
        assert isinstance(xfail_file, util_xfail.XFailFile | None)

        outcomes = [
            outcome
            for outcome in self
            if outcome.tentacle_role == outcome_column.tentacle_variant_role
        ]
        cell = tags.td()
        if len(outcomes) == 0:
            return cell

        outcomes.sort(key=lambda outcome: outcome.testgroup.testid)

        def get_decoration(
            outcomes: list[TestOutcome],
        ) -> typing.Callable[[tags.a], tags.html_tag]:
            has_failed = False
            has_passed = False
            has_skipped = False
            for outcome in outcomes:
                if outcome.test_outcome.outcome == Outcome.FAILED:
                    has_failed = True
                    continue
                if outcome.test_outcome.outcome in (
                    Outcome.PASSED,
                    Outcome.XFAILED,
                ):
                    has_passed = True
                    continue
                if outcome.test_outcome.outcome == Outcome.SKIPPED:
                    has_skipped = True
                    continue

            if has_failed + has_passed + has_skipped == 1:
                # Exactly one is true:
                if has_failed:
                    # all failed: bold
                    return lambda a: tags.strong(a)

                if has_passed:
                    # all passed: subscript italic
                    return lambda a: tags.sub(tags.em(a))

            # Flaky: italic
            return lambda a: tags.em(a)

        decorate = get_decoration(outcomes)

        for i, outcome in enumerate(outcomes):
            if i > 0:
                cell.add(" ")
            outcome_short = Outcome(outcome.test_outcome.outcome).short
            cell.add(
                decorate(
                    link(
                        label=outcome_short,
                        href=fix_links(outcome.testgroup.log_output),
                    )
                )
            )

        if xfail_file is not None and xfail_file.match(
            testgroup=self.testgroup.testgroup,
            test_name=self.test_name,
            board_variant=outcome_column.board_variant,
        ):
            cell.add(tags.br(), tags.sub(xfail_file.filename.name))

        return cell

    @property
    def icon(self) -> Outcome:
        return icon_test_outcome(outcomes=self)

    @property
    def has_failed(self) -> bool:
        return any(outcome.test_outcome.outcome == Outcome.FAILED for outcome in self)


@dataclasses.dataclass(slots=True, frozen=True, order=True, unsafe_hash=True)
class OutcomeColumn:
    mcu: str = dataclasses.field(compare=True)
    """
    Example: rp2,nrf
    """

    board_variant: str
    """
    Example: RPI_PICO2-RISCV
    """

    tentacle_variant_role: str = dataclasses.field(compare=True)
    """
    Example: 3c2a-RPI_PICO2-RISCV-second
    """

    def __post_init__(self) -> None:
        pass

    @property
    def header_lines(self) -> list[str]:
        """
        The lines of the column header - without the mcu.
        Example: ["5334-", "RPI_PICO2-", "RISCV"]
        """
        delimiter = util_constants.DELIMITER_SERIAL_BOARD
        parts = self.tentacle_variant_role.split(delimiter)
        return [
            *[part + delimiter for part in parts[:-1]],
            parts[-1],
        ]


@dataclasses.dataclass(slots=True)
class Group(list[OutcomesForOneTest]):
    """
    In the summary report, a group is a table with:
    * Rows: the tests
    * Columns: the tentacles
    * Cell: List of outcomes (fail, pass, pass)
    """

    testgroup: ResultTestGroup
    """
    Example: RUN-TESTS_STANDARD_NATIVE
    The group is related to many 'ResultTestGroup's.
    'testgroup' just references just one.
    """
    outcome_columns: set[OutcomeColumn] = dataclasses.field(default_factory=set)
    """
    The columns headers of the table.
    Example: 2d2d-LOLIN_D1_MINI,2d2a-ESP32_DEVKIT
    """
    _outcome_columns_sorted: list[OutcomeColumn] | None = None
    """
    The columns headers of the table but sorted.
    """
    _by_test_name: dict[str, OutcomesForOneTest] = dataclasses.field(
        default_factory=dict
    )
    """
    The index for 'find_or_new()': test_name -> the element of this list.
    Only valid while the list is built by 'find_or_new()'.
    """

    def __post_init__(self) -> None:
        assert isinstance(self.outcome_columns, set)
        assert isinstance(self._outcome_columns_sorted, list | None)

    @property
    def outcomes(self) -> typing.Iterator[TestOutcome]:
        """
        All outcomes of all tests in this group.
        """
        for outcomes_for_one_test in self:
            yield from outcomes_for_one_test

    @property
    def icon(self) -> Outcome:
        return icon_test_outcome(outcomes=self.outcomes)

    @property
    def outcome_columns_sorted(self) -> list[OutcomeColumn]:
        if self._outcome_columns_sorted is None:
            self._outcome_columns_sorted = sorted(self.outcome_columns)

        return self._outcome_columns_sorted

    def find_or_new(
        self,
        testgroup: ResultTestGroup,
        test_name: str,
    ) -> OutcomesForOneTest:
        outcomes_for_one_test = self._by_test_name.get(test_name)
        if outcomes_for_one_test is not None:
            return outcomes_for_one_test

        outcomes_for_one_test = OutcomesForOneTest(
            testgroup=testgroup,
            test_name=test_name,
        )
        self.append(outcomes_for_one_test)
        self._by_test_name[test_name] = outcomes_for_one_test
        return outcomes_for_one_test

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.group_name}, len={len(self)})"

    @property
    def group_name(self) -> str:
        return self.testgroup.testgroup

    @property
    def group_anchor(self) -> str:
        return anchor_testrunspec(label=self.group_name)

    @property
    def tentacle_reference(self) -> str:
        """
        Example: 5f2c-RPI_PICO_W
        This is the tentacle which is used as a reference.
        For example '6038-RPI_PICO_W' in 'RUN-MULTITESTS_MULTIBLUETOOTH' or 'RUN-MULTITESTS_MULTINET'.
        This pico is used the test bluetooth against.
        """
        return self.testgroup.tentacle_reference


class SummaryByTest(list[Group]):
    def find_or_new(self, testgroup: ResultTestGroup) -> Group:
        for group in self:
            if group.testgroup.testgroup == testgroup.testgroup:
                return group

        group = Group(testgroup=testgroup)
        self.append(group)
        return group

    @staticmethod
    def factory(
        testgroups: list[ResultTestGroup],
        only_failures: bool,
    ) -> SummaryByTest:
        """
        only_failures: Just keep tests with at least one failed outcome
        and drop the groups which then become empty.
        """
        groups = SummaryByTest()
        for testgroup in testgroups:
            group = groups.find_or_new(testgroup=testgroup)
            for test_outcome in testgroup.outcomes:
                outcomes_for_one_test = group.find_or_new(
                    testgroup=testgroup,
                    test_name=test_outcome.name,
                )
                group.outcome_columns.add(
                    OutcomeColumn(
                        mcu=testgroup.tentacle_mcu,
                        board_variant=testgroup.board_variant,
                        tentacle_variant_role=testgroup.tentacle_variant_role,
                    )
                )
                outcomes_for_one_test.append(
                    TestOutcome(
                        tentacle_role=testgroup.tentacle_variant_role,
                        test_outcome=test_outcome,
                        testgroup=testgroup,
                    )
                )

        if only_failures:
            for group in groups:
                group[:] = [o for o in group if o.has_failed]
            groups = SummaryByTest(g for g in groups if len(g) > 0)

        # Group by FUT, then by testrunspec
        groups.sort(key=lambda g: (g.testgroup.required_fut_order, g.group_name))
        groups.print()
        return groups

    def print(self) -> None:
        return
        for group in self:
            print(f"{group!r}")

        for group in self:
            print(group.testgroup_name)

            print("Header: ", end="")
            for tentacle_combination in group.tentacle_combinations:
                print(f"{tentacle_combination.tentacles},", end="")
            print("Done")

            for outcomes_for_one_test in group:
                assert isinstance(outcomes_for_one_test, OutcomesForOneTest)
                print(f"   test_name={outcomes_for_one_test.test_name}:", end="")

                for tentacle_combination in group.tentacle_combinations:
                    outcome = outcomes_for_one_test.get_outcome(tentacle_combination)
                    if outcome is None:
                        print("-,", end="")
                    else:
                        print(f"'{outcome.logfile_text}',", end="")
                    # outcome_text = ",".join(
                    #     outcome.test_outcome.outcome
                    #     for outcome in outcomes_for_one_test
                    # )
                    # print(f"  {outcomes_for_one_test.test_name}: {outcome_text}")
                print(" DONE")
                # break

        print("DONE")
