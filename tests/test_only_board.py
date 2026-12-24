"""
Test 'mptest test --only-board=...'
"""

from __future__ import annotations

import dataclasses

import pytest
from octoprobe.usb_tentacle.usb_baseclasses import Location
from octoprobe.usb_tentacle.usb_constants import HwVersion
from octoprobe.usb_tentacle.usb_tentacle import UsbPico, UsbTentacle
from octoprobe.util_baseclasses import OctoprobeAppExitException, TentacleInstance

from testbed_micropython import constants
from testbed_micropython.mptest.util_baseclasses import ArgsQuery
from testbed_micropython.tentacle_spec import (
    TentacleMicropython,
    TentacleSpecMicropython,
)
from testbed_micropython.tentacle_specs import LOLIN_D1_MINI, NUCLEO_WB55, RPI_PICO2
from testbed_micropython.testcollection import baseclasses_run, testrun_specs
from testbed_micropython.testcollection.baseclasses_spec import ConnectedTentacles
from testbed_micropython.testrunspecs import runtests


@dataclasses.dataclass
class Ttestparam:
    only_board: list[str]
    expected: list[str]
    flash_skip: bool = False

    @property
    def pytest_id(self) -> str:
        return ",".join(self.only_board) + ("-flash_skip" if self.flash_skip else "")


_ALL_PICO2 = ["RPI_PICO2", "RPI_PICO2-RISCV", "RPI_PICO2-ZEPHYR"]
_ALL_WB55 = ["NUCLEO_WB55", "NUCLEO_WB55-ZEPHYR"]

_TESTPARAMS = [
    Ttestparam([], ["ESP8266_GENERIC", *_ALL_WB55, *_ALL_PICO2]),
    # No variant given: All variants
    Ttestparam(["NUCLEO_WB55"], _ALL_WB55),
    # Only the given variant
    Ttestparam(["NUCLEO_WB55-ZEPHYR"], ["NUCLEO_WB55-ZEPHYR"]),
    Ttestparam(["NUCLEO_WB55-"], ["NUCLEO_WB55"]),
    # Several variants of the same board
    Ttestparam(
        ["RPI_PICO2-ZEPHYR", "RPI_PICO2-"],
        ["RPI_PICO2", "RPI_PICO2-ZEPHYR"],
    ),
    Ttestparam(["RPI_PICO2", "RPI_PICO2-RISCV"], _ALL_PICO2),
    # Several boards
    Ttestparam(
        ["RPI_PICO2-RISCV", "NUCLEO_WB55"],
        [*_ALL_WB55, "RPI_PICO2-RISCV"],
    ),
    # The tentacle_tag differs from the board
    Ttestparam(["LOLIN_D1_MINI-"], ["ESP8266_GENERIC"]),
    # flash_skip: The variant is only known if exactly one was selected
    Ttestparam(["NUCLEO_WB55"], ["NUCLEO_WB55-unknown"], flash_skip=True),
    Ttestparam(["NUCLEO_WB55-ZEPHYR"], ["NUCLEO_WB55-ZEPHYR"], flash_skip=True),
]


def _tentacle(*, serial: str, spec: TentacleSpecMicropython) -> TentacleMicropython:
    return TentacleMicropython(
        tentacle_instance=TentacleInstance(
            serial=serial,
            tentacle_spec=spec,
            hw_version_expected=HwVersion.V03,
            solder_version="1.0",
            testbed_name="testbed_micropython",
            testbed_instance="ch_hans_1",
        ),
        usb_tentacle=UsbTentacle(
            tentacle_hub_location=Location(3, [1]),
            pico_infra=UsbPico(
                location=Location(bus=1, path=[]), serial=None, serial_port=None
            ),
        ),
    )


def _get_board_variants(*, only_board: list[str], flash_skip: bool) -> list[str]:
    specs_todo = baseclasses_run.TestRunSpecs(
        [
            testrun_specs.TestRunSpec(
                label="TESTPERF",
                label_intuitive="perfbench.py",
                label_order="test_yyy",
                helptext="Run perftest on each board.",
                command=["run-perfbench.py"],
                required_fut=constants.EnumFut.FUT_MCU_ONLY,
                testrun_class=runtests.TestRunRunTests,
                timeout_s=60.0,
            )
        ]
    )
    # Two tentacles with the same spec: The variants must not be tested twice
    specs = [NUCLEO_WB55, NUCLEO_WB55, RPI_PICO2, LOLIN_D1_MINI]
    selected_tentacles = ConnectedTentacles(
        [_tentacle(serial=f"1c4{i}", spec=spec) for i, spec in enumerate(specs)]
    ).query_boards(
        query=ArgsQuery(only_test=set(only_board)),
        testrun_specs=specs_todo,
    )
    specs_todo.assign_tentacles(tentacles=selected_tentacles, flash_skip=flash_skip)
    return specs_todo[0].tsvs_todo.sorted_text


@pytest.mark.parametrize(
    "testparam", _TESTPARAMS, ids=lambda testparam: testparam.pytest_id
)
def test_only_board(testparam: Ttestparam) -> None:
    board_variants = _get_board_variants(
        only_board=testparam.only_board,
        flash_skip=testparam.flash_skip,
    )
    assert board_variants == testparam.expected


def test_only_board_unknown_variant() -> None:
    with pytest.raises(OctoprobeAppExitException, match="'NUCLEO_WB55-RISCV'"):
        _get_board_variants(only_board=["NUCLEO_WB55-RISCV"], flash_skip=False)
