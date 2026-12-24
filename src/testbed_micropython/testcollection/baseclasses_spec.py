"""
Classes required to define to specify the tests which have to run.
"""

from __future__ import annotations

import dataclasses
import enum
import logging
import typing

from octoprobe.lib_tentacle import TentacleUsbPort
from octoprobe.util_baseclasses import OctoprobeAppExitException
from octoprobe.util_micropython_boards import VARIANT_UNKNOWN

from ..constants import EnumFut
from ..mpbuild.build_api import BoardVariant
from ..mptest.util_baseclasses import ArgsQuery
from ..tentacle_spec import TentacleMicropython, TentacleSpecMicropython

logger = logging.getLogger(__name__)

if typing.TYPE_CHECKING:
    from ..testcollection.baseclasses_run import TestRunSpecs


class TestRole(enum.StrEnum):
    ROLE_INSTANCE0 = "instance0"
    """
    See the test script, could be WLAN-STAT.
    """
    ROLE_INSTANCE1 = "instance1"
    """
    See the test script, could be WLAN-AP.
    """


@dataclasses.dataclass(frozen=True, slots=True, unsafe_hash=True, order=True)
class TentacleVariant:
    tentacle: TentacleMicropython
    variant: str
    role: TestRole
    """
    Example: 0, 1, 2
    If '--count=3' is given, there will be a 'TestRunSpec' for each run!
    """

    def __post_init__(self) -> None:
        assert isinstance(self.tentacle, TentacleMicropython)
        assert isinstance(self.variant, str)
        assert isinstance(self.role, TestRole)

    def testrun_idx_text(self, idx0: int) -> str:
        """
        Example: 'a'
        """
        assert idx0 >= 0
        return chr(ord("a") + idx0)

    @property
    def board(self) -> str:
        tentacle_spec = self.tentacle.tentacle_spec
        assert isinstance(tentacle_spec, TentacleSpecMicropython)
        return tentacle_spec.board

    @property
    def board_variant(self) -> str:
        """
        Returns:
         'RPI_PICO2' for a default variant
         'RPI_PICO2-RISCV' for a variant
        """
        if self.variant == "":
            return self.board
        return f"{self.board}-{self.variant}"


@dataclasses.dataclass(frozen=True, slots=True, unsafe_hash=True, order=True)
class TentacleSpecVariant:
    tentacle_spec: TentacleSpecMicropython
    variant: str
    role: TestRole
    """
    Example: 0, 1, 2
    If '--count=3' is given, there will be a 'TestRunSpec' for each run!
    """

    def __post_init__(self) -> None:
        assert isinstance(self.tentacle_spec, TentacleSpecMicropython)
        assert isinstance(self.variant, str)
        assert isinstance(self.role, TestRole)

    def __repr__(self) -> str:
        return f"{self.board_variant}({self.role.name})"

    def equals(self, tentacle_variant: TentacleVariant) -> bool:
        assert isinstance(tentacle_variant, TentacleVariant)
        return (self.board_variant == tentacle_variant.board_variant) and (
            self.role == tentacle_variant.role
        )

    @property
    def board(self) -> str:
        return self.tentacle_spec.board

    @property
    def board_variant(self) -> str:
        """
        Returns:
         'RPI_PICO2' for a default variant
         'RPI_PICO2-RISCV' for a variant
        """
        if self.variant == "":
            return self.board
        return f"{self.board}-{self.variant}"


class TentacleSpecVariants(list[TentacleSpecVariant]):
    def __repr__(self) -> str:
        board_variants = [tsv.board_variant for tsv in self]
        boards_variants_text = ", ".join(board_variants)
        return f"TentacleSpecVariants({boards_variants_text})"

    @property
    def sorted_text(self) -> list[str]:
        return sorted([s.board_variant for s in self])


class ConnectedTentacles(list[TentacleMicropython]):
    def get_exclude_reference(
        self,
        exclude_reference: TentacleMicropython | None,
    ) -> ConnectedTentacles:
        if exclude_reference is None:
            return self
        assert isinstance(exclude_reference, TentacleMicropython)
        return ConnectedTentacles([t for t in self if exclude_reference is not t])

    def find_first_tentacle(self, board: str) -> TentacleMicropython | None:
        """
        Example 'board':
         * "RPI_PICO_W" (DEFAULT_REFERENCE_BOARD)
         * "" (ANY_REFERENCE_BOARD)

        Finds the first tentacle corresponding to 'board' and returns its tentacle.
        Returns None if not found.
        """
        assert isinstance(board, str)

        for t in self:
            if t.tentacle_spec.board == board:
                return t

        return None

    def query_boards(
        self,
        query: ArgsQuery,
        testrun_specs: TestRunSpecs,
        tentacle_reference: TentacleMicropython | None = None,
    ) -> ConnectedTentacles:
        assert isinstance(query, ArgsQuery)
        from ..testcollection.baseclasses_run import TestRunSpecs

        assert isinstance(testrun_specs, TestRunSpecs)
        assert isinstance(tentacle_reference, TentacleMicropython | None)

        connected_boards = {t.tentacle_spec.tentacle_tag for t in self}

        board_query_only = {BoardVariant.parse(o).board for o in query.only_test}

        def board_not_connected_warning(boards: set[str]) -> None:
            for board in boards:
                if board not in connected_boards:
                    logger.warning(
                        f"Argument --only-test: Board '{board}' not found. Connected boards are {','.join(sorted(connected_boards))}"
                    )

        board_not_connected_warning(boards=board_query_only)
        board_not_connected_warning(boards=query.skip_test)

        selected_boards = connected_boards
        if len(board_query_only) > 0:
            selected_boards.intersection_update(board_query_only)
        if len(query.skip_test) > 0:
            selected_boards.difference_update(query.skip_test)
        if len(query.only_tag) > 0:

            def get_only_tag() -> set[str]:
                def matched(t: TentacleMicropython) -> bool:
                    assert isinstance(t, TentacleMicropython)
                    for tag_spec in query.only_tag:
                        # Example tag_spec: mcu=rp2
                        # Example tag_spec: tier=1,2
                        query_tag, _, query_values = tag_spec.partition("=")
                        # Example query_tag: tier
                        # Example query_tag: 1,2
                        list_query_values = query_values.split(",")
                        # Example list_query_values: ["1", "2"]
                        value = t.get_tag(tag=query_tag)
                        if value not in list_query_values:
                            logger.debug(
                                f"{t.label}: '{tag_spec}' not satisfied: Exclude from tests."
                            )
                            return False
                    return True

                return {t.tentacle_spec.tentacle_tag for t in self if matched(t)}

            selected_boards.intersection_update(get_only_tag())

        selected_tentacles = [
            t for t in self if t.tentacle_spec.tentacle_tag in sorted(selected_boards)
        ]
        if len(board_query_only) > 0:
            # If a board with variant was specified. Example: --only-board=RPI_PICO2-RISCV
            # Then 'RISCV' has to be stored in the 'tentacle_state'.
            for connected_tentacle in selected_tentacles:
                variants = _get_variants_required(
                    tentacle_spec=connected_tentacle.tentacle_spec,
                    only_board=query.only_test,
                )
                if variants is not None:
                    connected_tentacle.tentacle_state.set_variants_required(variants)

        if tentacle_reference is not None:
            if testrun_specs.requires_reference_tentacle(selected_tentacles):
                if tentacle_reference not in selected_tentacles:
                    selected_tentacles.append(tentacle_reference)

        return ConnectedTentacles(selected_tentacles)

    def free_resources(self) -> None:
        for t in self:
            t.free_resources()

    @property
    def variants_required(self) -> dict[TentacleSpecMicropython, list[str]]:
        """
        The variants selected by '--only-board'.
        A tentacle_spec which is missing in the dict: All variants are required.
        """
        return {
            t.tentacle_spec: t.tentacle_state.variants_required
            for t in self
            if t.tentacle_state.variants_required is not None
        }

    @property
    def usb_ports_with_label(self) -> dict[str, TentacleUsbPort]:
        return {
            u.usb_port.usb_location: u for t in self for u in t.usb_ports_with_label
        }


def _get_variants_required(
    *,
    tentacle_spec: TentacleSpecMicropython,
    only_board: set[str],
) -> list[str] | None:
    """
    Evaluates '--only-board' for 'tentacle_spec'.

    Example only_board:
     * "RPI_PICO2-RISCV": returns ["RISCV"]
     * "RPI_PICO2-": returns [""]
     * "RPI_PICO2-", "RPI_PICO2-RISCV": returns ["", "RISCV"]
     * "RPI_PICO2": returns None: All variants are required
    """
    assert isinstance(tentacle_spec, TentacleSpecMicropython)
    assert isinstance(only_board, set)

    board_variants = [
        board_variant
        for board_variant in map(BoardVariant.parse, only_board)
        if board_variant.board == tentacle_spec.tentacle_tag
    ]
    if not all(b.has_variant_separator for b in board_variants):
        return None

    requested = {b.variant for b in board_variants}
    if len(requested) == 0:
        return None

    unknown = requested.difference(tentacle_spec.build_variants)
    if len(unknown) > 0:

        def join(variants: typing.Iterable[str]) -> str:
            return ", ".join(f"'{tentacle_spec.tentacle_tag}-{v}'" for v in variants)

        raise OctoprobeAppExitException(
            f"Argument --only-board: Unknown variant {join(sorted(unknown))}. Valid are {join(tentacle_spec.build_variants)}"
        )
    # Keep the order of 'build_variants'
    return [v for v in tentacle_spec.build_variants if v in requested]


def tentacle_spec_2_tsvs(
    *,
    tentacle_spec: TentacleSpecMicropython,
    role: TestRole,
    flash_skip: bool,
    variants_required: list[str] | None,
) -> list[TentacleSpecVariant]:
    """
    ["RP_PICO2W-default", "RP_PICO2W-RISCV"]

    variants_required: None: All variants
    """
    assert isinstance(tentacle_spec, TentacleSpecMicropython)

    assert isinstance(role, TestRole)

    variants = tentacle_spec.build_variants
    if variants_required is not None:
        variants = variants_required
    if (len(variants) > 1) and flash_skip:
        # This board supports multiple variants: If we do not flash, we do not know the variant...
        variants = [VARIANT_UNKNOWN]
    return [
        TentacleSpecVariant(tentacle_spec=tentacle_spec, variant=v, role=role)
        for v in variants
    ]


class TentacleSpecsMicropython(set[TentacleSpecMicropython]):
    def get_by_fut(self, fut: EnumFut) -> TentacleSpecsMicropython:
        return TentacleSpecsMicropython(spec for spec in self if fut in spec.futs)

    def get_tsvs(
        self,
        *,
        roles: list[TestRole],
        flash_skip: bool,
        variants_required: dict[TentacleSpecMicropython, list[str]],
    ) -> TentacleSpecVariants:
        s: set[TentacleSpecVariant] = set()
        for tentacle_spec in self:
            for role in roles:
                for tsv in tentacle_spec_2_tsvs(
                    tentacle_spec=tentacle_spec,
                    role=role,
                    flash_skip=flash_skip,
                    variants_required=variants_required.get(tentacle_spec),
                ):
                    s.add(tsv)

        return TentacleSpecVariants(sorted(s))
