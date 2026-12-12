from __future__ import annotations

import logging
import pathlib
import typing

import typer
from octoprobe.usb_tentacle.usb_constants import Switch

from . import util_mcp_constants, util_mcp_logging, util_mcp_tentacles

logger = logging.getLogger(__name__)

app = typer.Typer(pretty_exceptions_enable=False)

SerialOption = typing.Annotated[
    str,
    typer.Option(
        help="The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721')."
    ),
]
LogFolderOption = typing.Annotated[
    pathlib.Path,
    typer.Option(help="The directory to store the logfiles"),
]
BoardVariantOption = typing.Annotated[
    str,
    typer.Option(
        help="The board variant to flash. Must match the board variant used by 'highlevel-build-flash'."
    ),
]
ForceFlashOption = typing.Annotated[
    bool,
    typer.Option(
        help="Always flash. --no-force-flash: Flash only if the installed firmware differs (as 'mptest' does)."
    ),
]


@app.command(help="List connected tentacles")
def highlevel_list_tentacles(
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(
            help="The directory to store the build and flash logfiles",
        ),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_list_tentacles(poweron=False)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(help="Power on/off usb ports and switches of the tentacles")
def lowlevel_power(
    on: typing.Annotated[
        list[Switch] | None,
        typer.Option(help="Power ON given switch"),
    ] = None,
    off: typing.Annotated[
        list[Switch] | None,
        typer.Option(help="Power OFF given switch"),
    ] = None,
    serials: typing.Annotated[
        list[str] | None,
        typer.Option(
            help="Apply only to the selected tentacles. Might be short or long form ('4721' or 'e4641448133b-4721'). If not given: ALL tentacles."
        ),
    ] = None,
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(
            help="The directory to store the logfiles",
        ),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_power(on=on, off=off, serials=serials)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(help="Powercycle the DUT of the given tentacle")
def lowlevel_powercycle_dut(
    serial: typing.Annotated[
        str,
        typer.Option(
            help="The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').",
        ),
    ],
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(
            help="The directory to store the build and flash logfiles",
        ),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_powercycle_dut(serial=serial)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="Flash the firmware built by 'highlevel-build-flash' into LOG_FOLDER to a tentacle. No firmware is built."
)
def mediumlevel_flash(
    serial: typing.Annotated[
        str,
        typer.Option(
            help="The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').",
        ),
    ],
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(
            help="The directory to store the build and flash logfiles",
        ),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: typing.Annotated[
        str,
        typer.Option(
            help="The board variant to flash. Must match the board variant used by 'highlevel-build-flash'.",
        ),
    ] = "",
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_flash(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
    )
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(help="Build a firmware and flash it to a tentacle")
def highlevel_build_flash(
    serial: typing.Annotated[
        str,
        typer.Option(
            help="The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').",
        ),
    ],
    firmware_build: typing.Annotated[
        str,
        typer.Option(
            envvar="TESTBED_MICROPYTHON_FIRMWARE_BUILD",
            help="Directory of MicroPython-Repo to build the firmware from. Example: ~/micropython or  https://github.com/micropython/micropython.git@v1.24.1",
        ),
    ],
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(
            help="The directory to store the build and flash logfiles",
        ),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: typing.Annotated[
        str,
        typer.Option(
            help="The board variant to build.",
        ),
    ] = "",
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_build_and_flash(
        serial=serial,
        firmware_build=firmware_build,
        log_folder=log_folder,
        board_variant=board_variant,
    )
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_setup_infra()': Power on PICO_INFRA, verify the hardware version, power off the DUT and open all relays."
)
def ctx_function_setup_infra(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_setup_infra(serial=serial)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_prepare_dut()': Close the mpremote connection to the DUT and power off the DUT."
)
def ctx_function_prepare_dut(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_prepare_dut(serial=serial)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_setup_infa_and_dut()': Same as 'ctx_function_setup_infra', 'ctx_function_prepare_dut' and 'ctx_function_setup_dut_flash'."
)
def ctx_function_setup_infa_and_dut(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: BoardVariantOption = "",
    force_flash: ForceFlashOption = True,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_setup_infa_and_dut(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
        force_flash=force_flash,
    )
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_setup_dut_flash()': Flash the firmware to the DUT."
)
def ctx_function_setup_dut_flash(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: BoardVariantOption = "",
    force_flash: ForceFlashOption = True,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_setup_dut_flash(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
        force_flash=force_flash,
    )
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_setup_dut_on_and_mpremote()': Power on the DUT (if no serial port is visible) and connect mpremote to it."
)
def ctx_function_setup_dut_on_and_mpremote(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_setup_dut_on_and_mpremote(
        serial=serial
    )
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


@app.command(
    help="octoprobe 'CtxTestRun.function_teardown()': Power off the DUT, switch off the error LED and open all relays."
)
def ctx_function_teardown(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> None:
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)

    mscp_result = util_mcp_tentacles.mcp_ctx_function_teardown(serial=serial)
    json_text = util_mcp_tentacles.dataclasses_to_json(mscp_result)
    print(json_text)


if __name__ == "__main__":
    app()
