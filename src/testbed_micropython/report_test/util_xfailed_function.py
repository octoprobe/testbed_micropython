"""
PROPOSAL: Not used by the reports yet. Would replace the xfailed json files.

A xfailed list is a python function: It is called for a test on a board and
returns True if this test is expected to fail.

Example: tests/test_reports/xfailed_master_42.py
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable

from testbed_micropython import tentacle_specs
from testbed_micropython.tentacle_spec import TentacleSpecMicropython


@functools.cache
def _tentacle_specs() -> dict[str, TentacleSpecMicropython]:
    """
    tentacle_tag -> specification. Example key: RPI_PICO2
    If a tentacle_tag is used more than once, the first specification is taken.
    """
    specs: dict[str, TentacleSpecMicropython] = {}
    for spec in vars(tentacle_specs).values():
        if isinstance(spec, TentacleSpecMicropython) and spec.tentacle_tag != "":
            specs.setdefault(spec.tentacle_tag, spec)
    return specs


@dataclasses.dataclass(frozen=True, slots=True, kw_only=True)
class XFailedTest:
    """
    A test on a board: The parameter of the xfailed function.

    The outcome is not included on purpose: The function decides if a test is
    expected to fail, not if it failed.
    """

    testgroup: str
    """
    Example: RUN-TESTS_EXTMOD_HARDWARE
    """
    name: str
    """
    Example: extmod_hardware/machine_pwm.py
    """
    board_variant: str
    """
    Example: RPI_PICO2-RISCV
    """
    mcu: str
    """
    Example: rp2
    """

    @property
    def board(self) -> str:
        """
        The board without variant.
        Example: RPI_PICO2
        """
        return self.board_variant.partition("-")[0]

    @property
    def tentacle_spec(self) -> TentacleSpecMicropython | None:
        """
        The specification of the tentacle, see tentacle_specs.py.
        Example: tentacle_spec.get_tag("tier") returns "1"

        None: The board is not known, for example it has been renamed.
        """
        return _tentacle_specs().get(self.board)


XFailedFunction = Callable[[XFailedTest], bool]
