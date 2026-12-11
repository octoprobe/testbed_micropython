"""
Tentacle related functionality for the MCP server.

These functions are independent of MCP and may be tested standalone.

Conventions:
* A tentacle is identified by its serial, for example 'de6528b3cb38-5f33'.
  A unique prefix/suffix is also accepted, for example '5f33'.
* All USB access is serialized using a lock as the MCP server
  runs synchronous tools in worker threads.
* Nothing may be written to stdout: The stdio transport of the MCP
  server uses stdout. Output of octoprobe is redirected to stderr.
"""

from __future__ import annotations

import json
import logging
import pathlib
import time
import typing

from octoprobe import octoprobe, util_constants_uart_flakiness
from octoprobe.usb_tentacle.usb_constants import Switch
from octoprobe.usb_tentacle.usb_tentacle import UsbTentacles
from octoprobe.util_firmware_spec import FirmwareBuildSpec
from octoprobe.util_mcu import FILENAME_FLASHING
from octoprobe.util_micropython_boards import BoardVariant
from octoprobe.util_pyudev import UDEV_POLLER_LAZY, get_tty
from pydantic import BaseModel, ConfigDict, field_validator

from testbed_micropython import tentacle_spec, util_firmware_mpbuild
from testbed_micropython.mptest import util_testrunner

from . import util_mcp_logging

logger = logging.getLogger(__name__)


class McpResultException(BaseException):
    """
    We return with a mcp_result which will then be passed as a json-string to the agent.
    If the function was called by 'mptest ...', the this will trigger a SystemExit(0) exception.
    """

    def __init__(
        self, *args: typing.Any, mcp_result: BaseModel, **kwargs: typing.Any
    ) -> None:
        super().__init__(*args, **kwargs)
        self.mcp_result = mcp_result


class McpSystemExit(BaseException):
    """
    If the function was called by 'mptest ...', the this will trigger a SystemExit(1) exception.
    If the function was called by the mcp server, then this will become the 'outcome' property of the McpXyResult.
    """


class McpUserError(Exception):
    """
    An error caused by the arguments or the state of the testbed.
    The message is returned to the agent as 'outcome_error', no traceback is logged.
    """


class McpConnectedTentacle(BaseModel):
    model_config = ConfigDict(frozen=True)

    tenatcle_label: str
    tentacle_serial_number: str
    tentacle_spec_board: str
    tentacle_spec_build_variants: list[str]
    tentacle_spec_doc: str
    tentacle_spec_tags: str
    tentacle_spec_futs: list[str]
    tentacle_micropython_full_version_last: str
    tentacle_micropython_full_version_actual: str
    infra_usb_location: str
    infra_usb_serial_port: str
    probe_usb_location: str
    probe_usb_serial_port: str
    dut_usb_location: str
    dut_usb_serial_port: str

    @field_validator(
        "tentacle_spec_build_variants", "tentacle_spec_futs", mode="before"
    )
    @classmethod
    def validate_list_strings(cls, v: typing.Any) -> list[str]:
        if not isinstance(v, list):
            raise TypeError("Must be a list")
        for item in v:
            if not isinstance(item, str):
                raise TypeError("All items must be strings")
        return v

    def as_json_dict(self) -> dict[str, typing.Any]:
        return self.model_dump()

    @staticmethod
    def factory(tentacle: tentacle_spec.TentacleMicropython) -> McpConnectedTentacle:
        spec = tentacle.tentacle_spec
        assert isinstance(spec, tentacle_spec.TentacleSpecMicropython)
        state = tentacle.tentacle_state
        usb = tentacle.infra.usb_tentacle

        last_firmware_flashed = ""
        if state.last_firmware_flashed:
            last_firmware_flashed = (
                state.last_firmware_flashed.micropython_full_version_text
            )
        micropython_full_version_text = ""
        if state.has_firmware_spec:
            micropython_full_version_text = (
                state.firmware_spec.micropython_full_version_text
            )

        dut_usb_serial_port = "-"
        if usb.usb_port_dut.device_sysfs:
            dut_usb_serial_port = usb.usb_port_dut.device_sysfs.device

        return McpConnectedTentacle(
            tenatcle_label=tentacle.label_short,
            tentacle_serial_number=tentacle.tentacle_serial_number,
            tentacle_spec_board=spec.board,
            tentacle_spec_build_variants=spec.build_variants,
            tentacle_spec_doc=spec.doc,
            tentacle_spec_tags=spec.tags,
            tentacle_spec_futs=[fut.name for fut in spec.futs],
            tentacle_micropython_full_version_last=last_firmware_flashed,
            tentacle_micropython_full_version_actual=micropython_full_version_text,
            infra_usb_location=usb.pico_infra.location.short,
            infra_usb_serial_port=usb.pico_infra.serial_port or "",
            probe_usb_location=usb.pico_probe.location.short,
            probe_usb_serial_port=usb.pico_probe.serial_port or "",
            dut_usb_location=tentacle.infra.usb_location_dut,
            dut_usb_serial_port=dut_usb_serial_port,
        )


def mcp_list_tentacles(poweron: bool = False) -> list[McpConnectedTentacle]:
    try:
        connected_tentacles = util_testrunner.query_connected_tentacles_fast()
    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}")
        raise McpSystemExit(e) from e
    finally:
        connected_tentacles.free_resources()

    return [McpConnectedTentacle.factory(tentacle) for tentacle in connected_tentacles]


class McpPowercycleResult(BaseModel):
    tentacle: McpConnectedTentacle | None = None
    filename_python_log: str = ""
    outcome_error: str = "early failure"
    outcome_success: bool = False
    dut_serial_port: str = ""

    def set_success(self) -> None:
        self.outcome_error = ""
        self.outcome_success = True


class McpPowerResult(BaseModel):
    filename_python_log: str = ""
    outcome_error: str = "early failure"
    outcome_success: bool = False
    tentacles_switched: list[str] = []
    """
    The labels of the tentacles which have been switched.
    """

    def set_success(self) -> None:
        self.outcome_error = ""
        self.outcome_success = True


class McpCtxResult(BaseModel):
    filename_python_log: str = ""
    outcome_error: str = "early failure"
    outcome_success: bool = False
    tentacles: list[str] = []
    """
    The labels of the tentacles the CtxTestRun method has been applied to.
    """

    def set_success(self) -> None:
        self.outcome_error = ""
        self.outcome_success = True


class McpFlashResult(McpPowercycleResult):
    filename_output_flash: str = ""
    filename_firmware: str = ""


class McpBuildFlashResult(McpFlashResult):
    filename_output_build: str = ""


LOG_FOLDER_MPBUILD = "mpbuild"
LOG_FOLDER_FLASH = "flash"
FILENAME_FIRMWARE_SPEC = "firmware.spec"


def get_usb_tentacle(
    result: McpPowercycleResult,
    serial: str,
) -> tentacle_spec.TentacleMicropython:
    usb_tentacles = UsbTentacles.query(poweron=False)
    usb_tentacles_selected = usb_tentacles.select(serials=[serial])
    if len(usb_tentacles_selected) != 1:
        msg = f"Tentacle with serial '{serial}' is not connected!"
        logger.warning(msg)
        result.outcome_error = msg
        raise McpResultException(mcp_result=result)
    connected_tentacles = util_testrunner.instantiate_tentacles(
        usb_tentacles=usb_tentacles_selected
    )
    assert len(connected_tentacles) == 1
    connected_tentacle = connected_tentacles[0]
    result.tentacle = McpConnectedTentacle.factory(tentacle=connected_tentacle)
    return connected_tentacle


def mcp_powercycle_dut(serial: str) -> McpPowercycleResult:
    try:
        result = McpPowercycleResult(
            filename_python_log=str(util_mcp_logging.get_filename_log())
        )
        connected_tentacle = get_usb_tentacle(result=result, serial=serial)
        try:
            if not util_constants_uart_flakiness.PICO_INFRA_CONNECT_DURING_TEST:
                connected_tentacle.infra.load_base_code_if_needed()
            # Power off
            connected_tentacle.infra.switches.dut = False
            time.sleep(1.0)
            # Power on and wait for UDEV-event
            tty = connected_tentacle.dut.dut_mcu.application_mode_power_up(
                tentacle=connected_tentacle,
                udev=UDEV_POLLER_LAZY.udev_poller,
            )

            result.dut_serial_port = tty
            result.set_success()
            return result
        finally:
            connected_tentacle.free_resources()

    except McpResultException as e:
        assert result is e.mcp_result
        return result

    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}", exc_info=e)
        result.outcome_error = repr(e)
        return result


def _select_usb_tentacles(serials: list[str] | None) -> UsbTentacles:
    """
    serials: Select only these tentacles. None: Select ALL tentacles.
    """
    usb_tentacles = UsbTentacles.query(poweron=False)
    if serials is not None:
        for serial in serials:
            if len(usb_tentacles.select(serials=[serial])) == 0:
                raise McpUserError(f"Tentacle with serial '{serial}' is not connected!")
    return usb_tentacles.select(serials=serials)


def mcp_power(
    on: list[Switch] | None,
    off: list[Switch] | None,
    serials: list[str] | None,
) -> McpPowerResult:
    """
    Power on/off the given switches.
    serials: Apply only to the selected tentacles. None: Apply to ALL tentacles.
    """
    result = McpPowerResult(
        filename_python_log=str(util_mcp_logging.get_filename_log())
    )
    try:
        _on: list[Switch] = [] if on is None else on
        _off: list[Switch] = [] if off is None else off

        connected_tentacles = util_testrunner.instantiate_tentacles(
            usb_tentacles=_select_usb_tentacles(serials=serials)
        )
        try:
            for connected_tentacle in connected_tentacles:
                infra = connected_tentacle.infra
                infra.load_base_code_if_needed()
                for switch in _on:
                    infra.switches[switch].set(on=True)
                for switch in _off:
                    infra.switches[switch].set(on=False)
                result.tentacles_switched.append(connected_tentacle.label_short)
        finally:
            connected_tentacles.free_resources()

        result.set_success()
        return result

    except McpUserError as e:
        logger.warning(str(e))
        result.outcome_error = str(e)
        return result

    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}", exc_info=e)
        result.outcome_error = repr(e)
        return result


def mcp_build_and_flash(
    serial: str,
    firmware_build: str,
    log_folder: pathlib.Path,
    board_variant: str,
) -> McpBuildFlashResult:
    try:
        result = McpBuildFlashResult(
            filename_python_log=str(util_mcp_logging.get_filename_log())
        )
        connected_tentacle = get_usb_tentacle(result=result, serial=serial)
        try:
            if board_variant not in connected_tentacle.tentacle_spec.build_variants:
                msg = f"Tentacle '{serial}'/'{connected_tentacle.tentacle_spec.board}' supports {connected_tentacle.tentacle_spec.build_variants} but you provided '{board_variant}'!"
                logger.warning(msg)
                result.outcome_error = msg
                return result

            builder = util_firmware_mpbuild.Builder(
                variant=BoardVariant(
                    board=connected_tentacle.tentacle_spec.board,
                    variant=board_variant,
                ),
                mpbuild_artifacts=log_folder / LOG_FOLDER_MPBUILD,
            )
            repo_micropython_firmware = pathlib.Path(firmware_build).expanduser()
            if not repo_micropython_firmware.is_dir():
                msg = f"Expect '--firmware-build={firmware_build}' to point to a micropython-repo directory. But got: '{firmware_build}!"
                logger.warning(msg)
                result.outcome_error = msg
                return result

            result.filename_output_build = str(builder.docker_logfile)
            firmware_build_spec = builder.build(
                repo_micropython_firmware=repo_micropython_firmware
            )
            result.filename_firmware = str(firmware_build_spec.filename)
            _flash(
                result=result,
                connected_tentacle=connected_tentacle,
                firmware_build_spec=firmware_build_spec,
                log_folder=log_folder,
            )
            return result
        finally:
            connected_tentacle.free_resources()

    except McpResultException as e:
        assert result is e.mcp_result
        return result

    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}", exc_info=e)
        result.outcome_error = repr(e)
        return result


def _flash(
    result: McpFlashResult,
    connected_tentacle: tentacle_spec.TentacleMicropython,
    firmware_build_spec: FirmwareBuildSpec,
    log_folder: pathlib.Path,
) -> None:
    """
    Flash 'firmware_build_spec' to the DUT of 'connected_tentacle'.
    """
    connected_tentacle.tentacle_state.firmware_spec = firmware_build_spec
    connected_tentacle.tentacle_state.flash_force = True

    ctx = octoprobe.CtxTestRun(connected_tentacles=[connected_tentacle])
    directories_log = log_folder / LOG_FOLDER_FLASH
    result.filename_output_flash = str(directories_log / FILENAME_FLASHING)
    ctx.function_setup_infa_and_dut(
        udev_poller=UDEV_POLLER_LAZY.udev_poller,
        tentacle=connected_tentacle,
        directory_logs=directories_log,
    )
    connected_tentacle.dut.mp_remote_close()
    # The serial port of the DUT has changed by flashing: Query it again
    tty = get_tty(usb_location=connected_tentacle.infra.usb_location_dut)
    result.dut_serial_port = "" if tty is None else tty
    result.set_success()


def _read_firmware_spec(filename_spec: pathlib.Path) -> FirmwareBuildSpec:
    """
    Read a 'firmware.spec' as written by 'util_firmware_mpbuild.Builder.build()'.
    """
    values: dict[str, str] = {}
    for line in filename_spec.read_text().splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip()
    return FirmwareBuildSpec(
        board_variant=BoardVariant.factory(values["board_variant"]),
        micropython_full_version_text=values["micropython_full_version_text"],
        _filename=pathlib.Path(values["filename"]),
    )


def _find_firmware_spec(
    connected_tentacle: tentacle_spec.TentacleMicropython,
    log_folder: pathlib.Path,
    board_variant: str,
) -> FirmwareBuildSpec:
    """
    Find the firmware built by 'mcp_build_and_flash()' into 'log_folder'
    for the board of 'connected_tentacle' and 'board_variant'.
    """
    spec = connected_tentacle.tentacle_spec
    if board_variant not in spec.build_variants:
        raise McpUserError(
            f"Tentacle '{connected_tentacle.label_short}' supports {spec.build_variants} but you provided '{board_variant}'!"
        )

    filename_spec = (
        log_folder
        / LOG_FOLDER_MPBUILD
        / BoardVariant.build_name_normalized(board=spec.board, variant=board_variant)
        / FILENAME_FIRMWARE_SPEC
    )
    if not filename_spec.is_file():
        raise McpUserError(
            f"No firmware found: '{filename_spec}' does not exist. Use 'highlevel_build_flash' with the same 'log_folder' and 'board_variant' first!"
        )

    return _read_firmware_spec(filename_spec)


def mcp_flash(
    serial: str,
    log_folder: pathlib.Path,
    board_variant: str,
) -> McpFlashResult:
    """
    Flash the firmware which has been built by 'mcp_build_and_flash()' into 'log_folder'.
    'board_variant' must match the one used by 'mcp_build_and_flash()'.
    No firmware is built.
    """
    try:
        result = McpFlashResult(
            filename_python_log=str(util_mcp_logging.get_filename_log())
        )
        connected_tentacle = get_usb_tentacle(result=result, serial=serial)
        try:
            firmware_build_spec = _find_firmware_spec(
                connected_tentacle=connected_tentacle,
                log_folder=log_folder,
                board_variant=board_variant,
            )
            result.filename_firmware = str(firmware_build_spec.filename)
            _flash(
                result=result,
                connected_tentacle=connected_tentacle,
                firmware_build_spec=firmware_build_spec,
                log_folder=log_folder,
            )
            return result
        finally:
            connected_tentacle.free_resources()

    except McpResultException as e:
        assert result is e.mcp_result
        return result

    except McpUserError as e:
        logger.warning(str(e))
        result.outcome_error = str(e)
        return result

    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}", exc_info=e)
        result.outcome_error = repr(e)
        return result


#
# Wrappers around 'octoprobe.CtxTestRun'
#
CtxAction = typing.Callable[
    [octoprobe.CtxTestRun, list[tentacle_spec.TentacleMicropython]], None
]


def _mcp_ctx(
    serials: list[str] | None,
    action: CtxAction,
    board_variant: str | None = None,
    log_folder: pathlib.Path | None = None,
) -> McpCtxResult:
    """
    Instantiate the tentacles given by 'serials' (None: ALL tentacles)
    and call 'action' with a 'CtxTestRun'.

    board_variant: If not None: Before calling 'action', assign the firmware built by
      'mcp_build_and_flash()' into 'log_folder' to all MCU tentacles.
    """
    result = McpCtxResult(filename_python_log=str(util_mcp_logging.get_filename_log()))
    try:
        connected_tentacles = util_testrunner.instantiate_tentacles(
            usb_tentacles=_select_usb_tentacles(serials=serials)
        )
        try:
            tentacles = list(connected_tentacles)
            result.tentacles = [t.label_short for t in tentacles]
            if board_variant is not None:
                assert log_folder is not None
                # Find ALL firmwares before flashing the first tentacle
                for tentacle in tentacles:
                    if not tentacle.is_mcu:
                        continue
                    tentacle.tentacle_state.firmware_spec = _find_firmware_spec(
                        connected_tentacle=tentacle,
                        log_folder=log_folder,
                        board_variant=board_variant,
                    )
                    tentacle.tentacle_state.flash_force = True
            # Every mpmcp call is a fresh process/instance: Connect to PICO_INFRA
            for tentacle in tentacles:
                tentacle.infra.load_base_code_if_needed()
            action(octoprobe.CtxTestRun(connected_tentacles=tentacles), tentacles)
        finally:
            connected_tentacles.free_resources()

        result.set_success()
        return result

    except McpUserError as e:
        logger.warning(str(e))
        result.outcome_error = str(e)
        return result

    except Exception as e:
        logger.error(f"Terminating test due to: {e!r}", exc_info=e)
        result.outcome_error = repr(e)
        return result


def _directory_logs_flash(
    log_folder: pathlib.Path, tentacle: tentacle_spec.TentacleMicropython
) -> pathlib.Path:
    return log_folder / LOG_FOLDER_FLASH / tentacle.label_short


def mcp_ctx_function_setup_infra(serials: list[str] | None) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        for tentacle in tentacles:
            ctx.function_setup_infra(
                udev_poller=UDEV_POLLER_LAZY.udev_poller, tentacle=tentacle
            )

    return _mcp_ctx(serials=serials, action=action)


def mcp_ctx_function_prepare_dut(serials: list[str] | None) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        for tentacle in tentacles:
            ctx.function_prepare_dut(tentacle=tentacle)

    return _mcp_ctx(serials=serials, action=action)


def mcp_ctx_function_setup_infa_and_dut(
    serials: list[str] | None,
    log_folder: pathlib.Path,
    board_variant: str,
) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        for tentacle in tentacles:
            ctx.function_setup_infa_and_dut(
                udev_poller=UDEV_POLLER_LAZY.udev_poller,
                tentacle=tentacle,
                directory_logs=_directory_logs_flash(log_folder, tentacle),
            )

    return _mcp_ctx(
        serials=serials,
        action=action,
        board_variant=board_variant,
        log_folder=log_folder,
    )


def mcp_ctx_function_setup_dut_flash(
    serials: list[str] | None,
    log_folder: pathlib.Path,
    board_variant: str,
) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        for tentacle in tentacles:
            ctx.function_setup_dut_flash(
                udev_poller=UDEV_POLLER_LAZY.udev_poller,
                tentacle=tentacle,
                directory_logs=_directory_logs_flash(log_folder, tentacle),
            )

    return _mcp_ctx(
        serials=serials,
        action=action,
        board_variant=board_variant,
        log_folder=log_folder,
    )


def mcp_ctx_function_setup_dut_on_and_mpremote(
    serials: list[str] | None,
) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        for tentacle in tentacles:
            ctx.function_setup_dut_on_and_mpremote(
                udev_poller=UDEV_POLLER_LAZY.udev_poller, tentacle=tentacle
            )

    return _mcp_ctx(serials=serials, action=action)


def mcp_ctx_function_teardown(serials: list[str] | None) -> McpCtxResult:
    def action(
        ctx: octoprobe.CtxTestRun, tentacles: list[tentacle_spec.TentacleMicropython]
    ) -> None:
        ctx.function_teardown(active_tentacles=tentacles)

    return _mcp_ctx(serials=serials, action=action)


def dataclasses_to_dict(o: object) -> dict[str, typing.Any] | str:
    if isinstance(o, BaseModel):
        return o.model_dump()
    return str(0)


def dataclasses_to_json(o: object) -> str:
    json_text = json.dumps(o, indent=4, default=dataclasses_to_dict)
    return json_text


def main() -> None:
    json_text = dataclasses_to_json(mcp_list_tentacles())
    print(f"list_tentacles={json_text}")


if __name__ == "__main__":
    main()
