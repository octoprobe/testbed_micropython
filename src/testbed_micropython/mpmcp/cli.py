"""
mpmcp: The command line interface used by the agent.

Every command prints exactly one JSON envelope to stdout:

    {"ok": true,  "result": {...}, "error": null}
    {"ok": false, "result": {...} | null, "error": "..."}

The exit code is 0 if 'ok' is true, else 1.
Logging (and anything else written to stdout by libraries or subprocesses) goes to stderr.

Use 'mpmcp schema' to get the parameters of all commands as JSON Schema.
"""

from __future__ import annotations

import contextlib
import enum
import fcntl
import functools
import inspect
import json
import logging
import os
import pathlib
import sys
import traceback
import types
import typing

import typer
import typer.models
from octoprobe.usb_tentacle.usb_constants import Switch

from testbed_micropython import __version__

from . import util_mcp_constants, util_mcp_logging, util_mcp_tentacles

logger = logging.getLogger(__name__)

FILENAME_LOCK = pathlib.Path.home() / "mpmcp_results" / "mpmcp.lock"

app = typer.Typer(
    pretty_exceptions_enable=False,
    add_completion=True,
    help=__doc__,
)

TEXT_SERIAL = "The serial number of the tentacle. Might be short or long form ('4721' or 'e4641448133b-4721')."
TEXT_LOG_FOLDER = "The directory to store the logfile."
TEXT_LOG_FOLDER_FIRMWARE = "The directory where 'highlevel-build-flash' stored the firmware. MUST be the same as used by 'highlevel-build-flash'. The logfiles are stored here too."
TEXT_BOARD_VARIANT_FIRMWARE = (
    "Must match the board variant used by 'highlevel-build-flash'."
)

SerialOption = typing.Annotated[str, typer.Option(help=TEXT_SERIAL)]
# Every command has to call 'log_folder = log_folder.absolute()':
# The firmware programmers run with 'cwd' set to a subfolder of 'log_folder',
# a relative path would point to the wrong location.
LogFolderOption = typing.Annotated[pathlib.Path, typer.Option(help=TEXT_LOG_FOLDER)]
LogFolderFirmwareOption = typing.Annotated[
    pathlib.Path, typer.Option(help=TEXT_LOG_FOLDER_FIRMWARE)
]
BoardVariantFirmwareOption = typing.Annotated[
    str, typer.Option(help=TEXT_BOARD_VARIANT_FIRMWARE)
]
ForceFlashOption = typing.Annotated[
    bool,
    typer.Option(
        help="Always flash. --no-force-flash: Flash only if the installed firmware differs (as 'mptest' does)."
    ),
]


class LockError(Exception):
    pass


@contextlib.contextmanager
def _lock() -> typing.Iterator[None]:
    """
    Parallelism is not supported: Only one mpmcp command may access the testbed at a time.
    """
    FILENAME_LOCK.parent.mkdir(parents=True, exist_ok=True)
    with FILENAME_LOCK.open("a+") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as e:
            f.seek(0)
            owner = f.read().strip() or "unknown"
            raise LockError(
                f"Another mpmcp command is running ({owner}, lock '{FILENAME_LOCK}'). Wait till it is finished, never run mpmcp commands in parallel!"
            ) from e
        f.seek(0)
        f.truncate()
        f.write(f"pid={os.getpid()} argv={' '.join(sys.argv)}\n")
        f.flush()
        try:
            yield
        finally:
            f.seek(0)
            f.truncate()
            fcntl.flock(f, fcntl.LOCK_UN)


@contextlib.contextmanager
def _stdout_to_stderr() -> typing.Iterator[typing.TextIO]:
    """
    Redirect file descriptor 1 to stderr: This also catches output of subprocesses.
    Yields a stream to the original stdout: Only the JSON envelope is written to it.
    """
    sys.stdout.flush()
    fd_stdout = os.dup(1)
    os.dup2(2, 1)
    stdout_original = os.fdopen(fd_stdout, "w")
    try:
        with contextlib.redirect_stdout(sys.stderr):
            yield stdout_original
    finally:
        sys.stdout.flush()
        os.dup2(fd_stdout, 1)
        stdout_original.close()


def _to_jsonable(o: object) -> typing.Any:
    return json.loads(util_mcp_tentacles.dataclasses_to_json(o))


def _envelope(ok: bool, result: typing.Any, error: str | None) -> dict[str, typing.Any]:
    return {"ok": ok, "result": result, "error": error}


def _envelope_from_result(mcp_result: object) -> dict[str, typing.Any]:
    result = _to_jsonable(mcp_result)
    if isinstance(result, dict) and "outcome_success" in result:
        ok = bool(result["outcome_success"])
        error = None if ok else str(result.get("outcome_error", "failed"))
        return _envelope(ok=ok, result=result, error=error)
    return _envelope(ok=True, result=result, error=None)


def _run_command(
    func: typing.Callable[[], object], lock: bool
) -> dict[str, typing.Any]:
    try:
        with _lock() if lock else contextlib.nullcontext():
            return _envelope_from_result(func())
    except LockError as e:
        return _envelope(ok=False, result=None, error=str(e))
    except util_mcp_tentacles.McpResultException as e:
        return _envelope_from_result(e.mcp_result)
    except util_mcp_tentacles.McpSystemExit as e:
        return _envelope(ok=False, result=None, error=str(e))
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        return _envelope(ok=False, result=None, error=repr(e))


def _print_envelope(envelope: dict[str, typing.Any], stream: typing.TextIO) -> None:
    stream.write(json.dumps(envelope, indent=4) + "\n")
    stream.flush()


P = typing.ParamSpec("P")


def json_command(
    lock: bool = True,
) -> typing.Callable[[typing.Callable[P, object]], typing.Callable[P, None]]:
    """
    Decorator: The command returns its result, which is printed as JSON envelope.
    lock: Acquire the testbed lock while the command runs.
    """

    def decorator(func: typing.Callable[P, object]) -> typing.Callable[P, None]:
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> None:
            with _stdout_to_stderr() as stdout:
                envelope = _run_command(lambda: func(*args, **kwargs), lock=lock)
                _print_envelope(envelope, stdout)
            if not envelope["ok"]:
                raise typer.Exit(code=1)

        return wrapper

    return decorator


@app.command()
@json_command(lock=False)
def version() -> object:
    """
    Return the version of testbed_micropython.
    """
    return {"version": __version__}


@app.command()
@json_command()
def highlevel_list_tentacles(
    poweron: typing.Annotated[
        bool,
        typer.Option(
            help="If PICO_INFRA of a tentacle is unpowered, the tentacle is not found. --poweron powers PICO_INFRA on ALL tentacles before querying. Typically NOT required!"
        ),
    ] = False,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    List the tentacles connected via USB: Serial, board, USB locations,
    power state and the serial port of the DUT.

    This corresponds to 'mptest list-tentacles'.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_list_tentacles(poweron=poweron)


@app.command()
@json_command()
def lowlevel_power(
    on: typing.Annotated[
        list[Switch] | None,
        typer.Option(help="The switch to power ON. May be given several times."),
    ] = None,
    off: typing.Annotated[
        list[Switch] | None,
        typer.Option(help="The switch to power OFF. May be given several times."),
    ] = None,
    serials: typing.Annotated[
        list[str] | None,
        typer.Option(
            help="Apply only to these tentacles. Might be short or long form ('4721' or 'e4641448133b-4721'). May be given several times. If not given: Apply to ALL connected tentacles!"
        ),
    ] = None,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    Power on/off switches of tentacles.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_power(on=on, off=off, serials=serials)


@app.command()
@json_command()
def lowlevel_powercycle_dut(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    Powercycle the DUT of the tentacle with the given serial.
    This might be used when a cpu crashed and has to be recovered.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_powercycle_dut(serial=serial)


@app.command()
@json_command()
def mediumlevel_flash(
    serial: SerialOption,
    log_folder: LogFolderFirmwareOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: BoardVariantFirmwareOption = "",
) -> object:
    """
    Flash a firmware to a tentacle. No firmware is built.
    The firmware must have been built before by 'highlevel-build-flash' using the same 'log-folder'.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_flash(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
    )


@app.command()
@json_command()
def highlevel_build_flash(
    serial: SerialOption,
    firmware_build: typing.Annotated[
        str,
        typer.Option(
            envvar="TESTBED_MICROPYTHON_FIRMWARE_BUILD",
            help="Directory of MicroPython-Repo to build the firmware from. Typically './micropython'. Example: ~/micropython or https://github.com/micropython/micropython.git@v1.24.1",
        ),
    ],
    log_folder: typing.Annotated[
        pathlib.Path,
        typer.Option(help="The directory to store the build and flash logfiles."),
    ] = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: typing.Annotated[
        str, typer.Option(help="The board variant to build.")
    ] = "",
) -> object:
    """
    Build a firmware and flash it to a tentacle.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_build_and_flash(
        serial=serial,
        firmware_build=firmware_build,
        log_folder=log_folder,
        board_variant=board_variant,
    )


@app.command()
@json_command()
def ctx_function_setup_infra(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    octoprobe 'CtxTestRun.function_setup_infra()': Power on PICO_INFRA, verify the hardware version, power off the DUT and open all relays.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_setup_infra(serial=serial)


@app.command()
@json_command()
def ctx_function_prepare_dut(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    octoprobe 'CtxTestRun.function_prepare_dut()': Close the mpremote connection to the DUT and power off the DUT.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_prepare_dut(serial=serial)


@app.command()
@json_command()
def ctx_function_setup_infa_and_dut(
    serial: SerialOption,
    log_folder: LogFolderFirmwareOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: BoardVariantFirmwareOption = "",
    force_flash: ForceFlashOption = True,
) -> object:
    """
    octoprobe 'CtxTestRun.function_setup_infa_and_dut()': Same as 'ctx-function-setup-infra', 'ctx-function-prepare-dut' and 'ctx-function-setup-dut-flash'.
    The firmware must have been built before by 'highlevel-build-flash' using the same 'log-folder' and 'board-variant'.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_setup_infa_and_dut(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
        force_flash=force_flash,
    )


@app.command()
@json_command()
def ctx_function_setup_dut_flash(
    serial: SerialOption,
    log_folder: LogFolderFirmwareOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
    board_variant: BoardVariantFirmwareOption = "",
    force_flash: ForceFlashOption = True,
) -> object:
    """
    octoprobe 'CtxTestRun.function_setup_dut_flash()': Flash the firmware to the DUT.
    The firmware must have been built before by 'highlevel-build-flash' using the same 'log-folder' and 'board-variant'.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_setup_dut_flash(
        serial=serial,
        log_folder=log_folder,
        board_variant=board_variant,
        force_flash=force_flash,
    )


@app.command()
@json_command()
def ctx_function_setup_dut_on_and_mpremote(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    octoprobe 'CtxTestRun.function_setup_dut_on_and_mpremote()': Power on the DUT (if no serial port is visible) and connect mpremote to it.
    Then the firmware version is read via mpremote to verify REPL access.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_setup_dut_on_and_mpremote(serial=serial)


@app.command()
@json_command()
def ctx_function_teardown(
    serial: SerialOption,
    log_folder: LogFolderOption = util_mcp_constants.DIRECTORY_MPMCP_LOGS,
) -> object:
    """
    octoprobe 'CtxTestRun.function_teardown()': Power off the DUT, switch off the error LED and open all relays.
    """
    log_folder = log_folder.absolute()
    util_mcp_logging.mcp_init_logging(directory_logs=log_folder)
    return util_mcp_tentacles.mcp_ctx_function_teardown(serial=serial)


def _type_schema(annotation: typing.Any) -> dict[str, typing.Any]:
    origin = typing.get_origin(annotation)
    args = typing.get_args(annotation)
    if origin in (typing.Union, types.UnionType):
        not_none = [a for a in args if not isinstance(a, type(None))]
        assert len(not_none) == 1, annotation
        return _type_schema(not_none[0])
    if origin is list:
        return {"type": "array", "items": _type_schema(args[0])}
    if isinstance(annotation, type):
        if issubclass(annotation, enum.Enum):
            return {"type": "string", "enum": [str(e.value) for e in annotation]}
        if issubclass(annotation, bool):
            return {"type": "boolean"}
        if issubclass(annotation, int):
            return {"type": "integer"}
        if issubclass(annotation, float):
            return {"type": "number"}
        if issubclass(annotation, pathlib.Path):
            return {"type": "string", "format": "path"}
    return {"type": "string"}


def _param_schema(
    name: str, annotation: typing.Any, default: typing.Any
) -> tuple[dict[str, typing.Any], bool]:
    """
    Returns the JSON Schema of a parameter and if it is required.
    """
    info: typer.models.ParameterInfo | None = None
    if typing.get_origin(annotation) is typing.Annotated:
        annotation, *extras = typing.get_args(annotation)
        infos = [e for e in extras if isinstance(e, typer.models.ParameterInfo)]
        info = infos[0] if infos else None

    _schema = _type_schema(annotation)
    if info is not None and info.help:
        _schema["description"] = info.help

    flag = "--" + name.replace("_", "-")
    if isinstance(info, typer.models.ArgumentInfo):
        _schema["cli"] = f"[{name.upper()}]"
    elif _schema["type"] == "boolean":
        _schema["cli"] = f"{flag}/--no-{flag[2:]}"
    elif _schema["type"] == "array":
        _schema["cli"] = f"{flag} VALUE [{flag} VALUE ...]"
    else:
        _schema["cli"] = f"{flag} VALUE"
    if info is not None and isinstance(info.envvar, str):
        _schema["envvar"] = info.envvar

    required = default is inspect.Parameter.empty
    if not required and default is not None:
        _schema["default"] = (
            str(default) if isinstance(default, pathlib.Path) else default
        )
    return _schema, required


def _command_schema(
    callback: typing.Callable[..., typing.Any],
) -> dict[str, typing.Any]:
    func = inspect.unwrap(callback)
    hints = typing.get_type_hints(func, include_extras=True)
    properties: dict[str, typing.Any] = {}
    required: list[str] = []
    for name, parameter in inspect.signature(func).parameters.items():
        properties[name], is_required = _param_schema(
            name=name, annotation=hints[name], default=parameter.default
        )
        if is_required:
            required.append(name)
    return {
        "description": inspect.getdoc(func) or "",
        "parameters": {
            "type": "object",
            "properties": properties,
            "required": required,
        },
    }


def _commands() -> dict[str, typing.Callable[..., typing.Any]]:
    commands: dict[str, typing.Callable[..., typing.Any]] = {}
    for info in app.registered_commands:
        assert info.callback is not None
        name = info.name or info.callback.__name__.replace("_", "-")
        commands[name] = info.callback
    return commands


@app.command()
@json_command(lock=False)
def schema(
    command: typing.Annotated[
        str | None,
        typer.Argument(help="Only this command. Default: All commands."),
    ] = None,
) -> object:
    """
    Print the parameters of the commands as JSON Schema.
    'cli' gives the command line syntax of a parameter.
    """
    all_commands = _commands()
    names = list(all_commands) if command is None else [command]
    commands: dict[str, typing.Any] = {}
    for name in names:
        try:
            callback = all_commands[name]
        except KeyError as e:
            raise util_mcp_tentacles.McpSystemExit(
                f"Unknown command '{name}'. Known: {', '.join(all_commands)}"
            ) from e
        commands[name] = _command_schema(callback)
    return {"commands": commands}


def main() -> None:
    """
    Entry point: Usage errors (unknown command, missing option, ...) are returned as JSON envelope too.
    """
    try:
        # standalone_mode=False: Exceptions are raised and the exit code is returned instead of calling sys.exit()
        exit_code = app(standalone_mode=False)
    except typer.TyperException as e:
        # Includes the usage errors of typers built in click.
        msg = e.format_message()
        ctx = getattr(e, "ctx", None)
        if ctx is not None:
            msg = f"{msg}\n{ctx.get_usage()}\nTry '{ctx.command_path} --help' or 'mpmcp schema'."
        _print_envelope(_envelope(ok=False, result=None, error=msg), sys.stdout)
        sys.exit(1)
    except typer.Abort:
        _print_envelope(_envelope(ok=False, result=None, error="Aborted"), sys.stdout)
        sys.exit(1)
    sys.exit(exit_code if isinstance(exit_code, int) else 0)


if __name__ == "__main__":
    main()
