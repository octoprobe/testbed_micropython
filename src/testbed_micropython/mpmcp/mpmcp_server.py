"""
MCP server for testbed_micropython.

Uses the official MCP python sdk (mcp>=2), where 'FastMCP' was renamed to 'MCPServer'.

"""

from __future__ import annotations

import contextlib
import pathlib
import typing

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from octoprobe.usb_tentacle.usb_constants import Switch

from testbed_micropython import __version__

from . import (
    util_mcp_constants,
    util_mcp_logging,
    util_mcp_skills,
    util_mcp_tentacles,
)

DIRECTORY_OF_THIS_FILE = pathlib.Path(__file__).parent
DIRECTORY_RESOURCES = DIRECTORY_OF_THIS_FILE / "resources"
SKILL_CATALOG = util_mcp_skills.SkillCatalog(DIRECTORY_RESOURCES / "skills")


@contextlib.contextmanager
def _tool_errors() -> typing.Iterator[None]:
    """
    A ToolError reaches the model with its message.
    Any other exception is reported as a generic 'Error executing tool'.
    """
    try:
        yield
    except util_mcp_tentacles.McpSystemExit as e:
        raise ToolError(str(e)) from e


mcp = MCPServer(
    name="testbed_micropython",
    version=__version__,
    instructions=(DIRECTORY_RESOURCES / "instructions.md").read_text(),
    resources=list(SKILL_CATALOG.resources()),
    extensions=[SKILL_CATALOG.extension()],
)


@mcp.tool()
def get_version() -> str:
    """Return the version of testbed_micropython."""
    return __version__


@mcp.tool()
def highlevel_list_tentacles(
    poweron: bool = False,
) -> list[util_mcp_tentacles.McpConnectedTentacle]:
    """
    List the tentacles connected via USB: Serial, board, USB locations,
    power state and the serial port of the DUT.

    This corresponds to 'mpmcp highlevel-list-tentacles'.

    poweron: If PICO_INFRA of a tentacle is unpowered, the tentacle is not found.
    poweron=True powers PICO_INFRA on ALL tentacles before querying. Typically NOT required!

    This corresponds to 'mptest list-tentacles'.
    """
    with _tool_errors():
        return util_mcp_tentacles.mcp_list_tentacles(poweron=poweron)


@mcp.tool()
def lowlevel_power(
    on: list[Switch] | None = None,
    off: list[Switch] | None = None,
    serials: list[str] | None = None,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> util_mcp_tentacles.McpPowerResult:
    """
    Power on/off switches of tentacles.

    This corresponds to 'mpmcp lowlevel-power'.

    on: The switches to power ON.
    off: The switches to power OFF.
    serials: Apply only to these tentacles. Might be short or long form ('4721' or 'e4641448133b-4721').
      None: Apply to ALL connected tentacles!
    log_folder: The directory to store the logfile.
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_power(on=on, off=off, serials=serials)


@mcp.tool()
def lowlevel_powercycle_dut(serial: str) -> util_mcp_tentacles.McpPowercycleResult:
    """
    Powercycle a tentacle with the given serial. This might be used when a cpu crashed and has to be recovered.

    This corresponds to 'mpmcp lowlevel-powercycle-dut'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721')."
    """
    with _tool_errors():
        return util_mcp_tentacles.mcp_powercycle_dut(serial=serial)


@mcp.tool()
def mediumlevel_flash(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS
    / util_mcp_constants.FILENAME_MPMCP_LOG,
    board_variant: str = "",
) -> util_mcp_tentacles.McpFlashResult:
    """
    Flash a firmware to a tentacle. No firmware is built.
    The firmware must have been built before by 'highlevel_build_flash' using the same 'log_folder'.

    This corresponds to 'mpmcp mediumlevel-flash'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721')."
    log_folder: The directory where 'highlevel_build_flash' stored the firmware. The flash logfiles are stored here too.
    board_variant: The board variant to flash. Must match the 'board_variant' used by 'highlevel_build_flash'.
    """
    with _tool_errors():
        return util_mcp_tentacles.mcp_flash(
            serial=serial,
            log_folder=log_folder,
            board_variant=board_variant,
        )


@mcp.tool()
def highlevel_build_flash(
    serial: str,
    firmware_build: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS
    / util_mcp_constants.FILENAME_MPMCP_LOG,
    board_variant: str = "",
) -> util_mcp_tentacles.McpBuildFlashResult:
    """
    Build a firmware and flash it to a tentacle.

    This corresponds to 'mpmcp highlevel-build-flash'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721')."
    firmware_build: Directory of MicroPython-Repo to build the firmware from. Typically './micropython'.
    log_folder: The directory to store the build and flash logfiles
    board_variant: The board variant to build
    """
    with _tool_errors():
        return util_mcp_tentacles.mcp_build_and_flash(
            serial=serial,
            firmware_build=firmware_build,
            log_folder=log_folder,
            board_variant=board_variant,
        )


@mcp.tool()
def ctx_function_setup_infra(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_setup_infra()': Power on PICO_INFRA, verify the hardware version, power off the DUT and open all relays.

    This corresponds to 'mpmcp ctx-function-setup-infra'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory to store the logfile.
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_setup_infra(serial=serial)


@mcp.tool()
def ctx_function_prepare_dut(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_prepare_dut()': Close the mpremote connection to the DUT and power off the DUT.

    This corresponds to 'mpmcp ctx-function-prepare-dut'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory to store the logfile.
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_prepare_dut(serial=serial)


@mcp.tool()
def ctx_function_setup_infa_and_dut(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: str = "",
    force_flash: bool = True,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_setup_infa_and_dut()': Same as 'ctx_function_setup_infra', 'ctx_function_prepare_dut' and 'ctx_function_setup_dut_flash'.
    The firmware must have been built before by 'highlevel_build_flash' using the same 'log_folder' and 'board_variant'.

    This corresponds to 'mpmcp ctx-function-setup-infa-and-dut'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory where 'highlevel_build_flash' stored the firmware. The logfiles are stored here too.
    board_variant: Must match the 'board_variant' used by 'highlevel_build_flash'.
    force_flash: True: Always flash. False: Flash only if the installed firmware differs (as 'mptest' does).
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_setup_infa_and_dut(
            serial=serial,
            log_folder=log_folder,
            board_variant=board_variant,
            force_flash=force_flash,
        )


@mcp.tool()
def ctx_function_setup_dut_flash(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: str = "",
    force_flash: bool = True,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_setup_dut_flash()': Flash the firmware to the DUT.
    The firmware must have been built before by 'highlevel_build_flash' using the same 'log_folder' and 'board_variant'.

    This corresponds to 'mpmcp ctx-function-setup-dut-flash'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory where 'highlevel_build_flash' stored the firmware. The logfiles are stored here too.
    board_variant: Must match the 'board_variant' used by 'highlevel_build_flash'.
    force_flash: True: Always flash. False: Flash only if the installed firmware differs (as 'mptest' does).
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_setup_dut_flash(
            serial=serial,
            log_folder=log_folder,
            board_variant=board_variant,
            force_flash=force_flash,
        )


@mcp.tool()
def ctx_function_setup_dut_on_and_mpremote(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_setup_dut_on_and_mpremote()': Power on the DUT (if no serial port is visible) and connect mpremote to it.
    Then the firmware version is read via mpremote to verify REPL access.

    This corresponds to 'mpmcp ctx-function-setup-dut-on-and-mpremote'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory to store the logfile.
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_setup_dut_on_and_mpremote(
            serial=serial
        )


@mcp.tool()
def ctx_function_teardown(
    serial: str,
    log_folder: pathlib.Path = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> util_mcp_tentacles.McpCtxResult:
    """
    octoprobe 'CtxTestRun.function_teardown()': Power off the DUT, switch off the error LED and open all relays.

    This corresponds to 'mpmcp ctx-function-teardown'.

    serial: The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721').
    log_folder: The directory to store the logfile.
    """
    with _tool_errors(), util_mcp_logging.mcp_log_folder(log_folder=log_folder):
        return util_mcp_tentacles.mcp_ctx_function_teardown(serial=serial)


def main() -> None:
    util_mcp_logging.mcp_init_logging(
        # directory_logs=util_mcp_constants.DIRECTORY_MPMCP_LOGS
        directory_logs=pathlib.Path.cwd()
    )
    request_timeout = 300  # 5 minutes in seconds
    mcp.run(request_timeout=request_timeout)  # type: ignore[call-overload]

    # mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
