import pathlib

from mpbuild.board_database import Board, Database
from octoprobe.util_subprocess import subprocess_run


def board_specific_download(
    logfile: pathlib.Path,
    db: Database,
    board: Board,
    variant: str | None = None,
) -> None:
    if board.name == "ARDUINO_NANO_33_BLE_SENSE":
        # mpbuild build ARDUINO_NANO_33_BLE_SENSE``` fails with `The build target requires a Bluetooth LE stack.`.

        # * The micropython github ci pipeline installs the driver

        # See: https://github.com/micropython/micropython/blob/master/tools/ci.sh
        # See: https://github.com/micropython/micropython/blob/master/ports/nrf/drivers/bluetooth/download_ble_stack.sh

        # ```bash
        # function ci_nrf_build {
        #     ports/nrf/drivers/bluetooth/download_ble_stack.sh s140_nrf52_6_1_1
        #     ...
        # ```
        subprocess_run(
            args=[
                "ports/nrf/drivers/bluetooth/download_ble_stack.sh",
                "s140_nrf52_6_1_1",
            ],
            cwd=db.mpy_root_directory,
            logfile=logfile.with_stem(f"{logfile.stem}_board_specific"),
            timeout_s=10.0,
        )

    if board.name == "SEEED_XIAO_NRF52":
        # Same as above, but this board requires a newer Bluetooth LE stack.
        subprocess_run(
            args=[
                "ports/nrf/drivers/bluetooth/download_ble_stack.sh",
                "s140_nrf52_7_3_0",
            ],
            cwd=db.mpy_root_directory,
            logfile=logfile.with_stem(f"{logfile.stem}_board_specific"),
            timeout_s=30.0,
        )


def tweak_build_folder(
    board: Board,
    variant: str | None = None,
) -> str | None:
    if board.name == "ARDUINO_NANO_33_BLE_SENSE":
        return "build-ARDUINO_NANO_33_BLE_SENSE-s140"
    if board.name == "SEEED_XIAO_NRF52":
        return "build-SEEED_XIAO_NRF52-s140"
    return None


def tweak_firmware_filename(
    board: Board,
    variant: str | None = None,
) -> str | None:
    if board.name == "SEEED_XIAO_NRF52":
        # The default make target of this board is 'uf2': 'firmware.bin' is not built.
        return "firmware.hex"
    return None


def tweak_extra_args(
    board: Board,
    variant: str | None = None,
) -> list[str]:
    """
    Additional arguments for 'make -C ports/<port>'.
    """
    if board.port.name == "psoc-edge":
        # The build container 'micropython/build-micropython-psoc-edge' (2026-07-15)
        # ships arm-none-eabi-gcc 12.2.1 without 'gmp.h':
        # Building 'micropython_checks.so' (py/gccplugin.mk) fails:
        #   fatal error: gmp.h: No such file or directory
        #   Error: failed building plugin for arm-none-eabi-gcc. Use MICROPY_USE_COMPILER_PLUGIN=none to disable it
        # TODO: Remove as soon as the container is fixed upstream.
        return ["MICROPY_USE_COMPILER_PLUGIN=none"]
    return []
