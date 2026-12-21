"""
Build the MicroPython zephyr port (ports/zephyr) for a tentacle board.

This is the zephyr counterpart of 'mpbuild/build_api.py'.

A tentacle selects the zephyr build using the variant 'ZEPHYR':
  tags="build_variants=:ZEPHYR,..."  ->  'RPI_PICO' and 'RPI_PICO-ZEPHYR'

The firmware has to be compatible with the stock MicroPython firmware
to allow octoprobe to flash and to connect to the DUT:
 * USB VID/PID: The zephyr firmware uses the same USB VID/PID as the stock firmware.
   octoprobe uses it to find the tty of the DUT.
 * 'sys.implementation._build': Is set to '<board>-ZEPHYR'.
   octoprobe uses it to verify the installed firmware.
 * Firmware format: The format expected by the programmer (uf2 for picotool, dfu for dfu-util).
"""

from __future__ import annotations

import dataclasses
import logging
import os
import pathlib
import re
import subprocess
import time
import typing

from octoprobe.lib_tentacle_dut import VERSION_IMPLEMENTATION_SEPARATOR
from octoprobe.util_baseclasses import UsbID
from octoprobe.util_mcu_pico import RPI_PICO2_USB_ID, RPI_PICO_USB_ID
from octoprobe.util_mcu_pyboard import NUCLEO_WB55_USB_ID
from octoprobe.util_micropython_boards import BoardVariant, VARIANT_SEPARATOR

from ..mpbuild.build_api import MpbuildException

logger = logging.getLogger(__name__)

ZEPHYR_VARIANT = "ZEPHYR"

# Keep in sync with 'build_image.sh'
ZEPHYR_VERSION = "v4.5.0"
ZEPHYR_BUILD_CONTAINER = f"micropython/build-micropython-zephyr:{ZEPHYR_VERSION}"

DIRECTORY_DOCKERFILE = pathlib.Path(__file__).parent
"""
Contains the 'Dockerfile' for ZEPHYR_BUILD_CONTAINER
"""

DIRECTORY_BOARDS = pathlib.Path(__file__).parent / "boards"
"""
Octoprobe specific '<zephyr_board_normalized>.conf' and '<zephyr_board_normalized>.overlay'.
"""


class MpbuildZephyrException(MpbuildException):
    """
    Thrown if the zephyr build fails.
    Only contains a text: May be pickled to be sent between processes.
    """


@dataclasses.dataclass(frozen=True, slots=True)
class ZephyrBoard:
    board: str
    """
    The micropython board name as used by the tentacle. Example: 'RPI_PICO'
    """
    zephyr_board: str
    """
    Example: 'rpi_pico2/rp2350a/m33'
    """
    usb_id: UsbID
    """
    The USB VID/PID the stock micropython firmware uses in application mode.
    """
    dfu_address: int | None = None
    """
    None: Flash 'zephyr.uf2'.
    Else: Convert 'zephyr.bin' into 'firmware.dfu' (dfu-util) using this flash address.
    """

    @property
    def zephyr_board_normalized(self) -> str:
        """
        Example: 'rpi_pico2/rp2350a/m33' -> 'rpi_pico2_rp2350a_m33'
        """
        return self.zephyr_board.replace("/", "_")

    @property
    def build_name(self) -> str:
        """
        'sys.implementation._build'. Example: 'RPI_PICO-ZEPHYR'
        """
        return f"{self.board}{VARIANT_SEPARATOR}{ZEPHYR_VARIANT}"

    @property
    def build_folder_relative(self) -> pathlib.Path:
        """
        Relative to the micropython repo.
        """
        return pathlib.Path("ports/zephyr") / f"build-{self.build_name}"

    def extra_files(self, suffix: str) -> pathlib.Path | None:
        filename = DIRECTORY_BOARDS / f"{self.zephyr_board_normalized}{suffix}"
        if filename.is_file():
            return filename
        return None


ZEPHYR_BOARDS: dict[str, ZephyrBoard] = {
    b.board: b
    for b in (
        ZephyrBoard(
            board="RPI_PICO",
            zephyr_board="rpi_pico",
            usb_id=RPI_PICO_USB_ID.application,
        ),
        ZephyrBoard(
            board="RPI_PICO2",
            zephyr_board="rpi_pico2/rp2350a/m33",
            usb_id=RPI_PICO2_USB_ID.application,
        ),
        ZephyrBoard(
            board="NUCLEO_WB55",
            zephyr_board="nucleo_wb55rg",
            usb_id=NUCLEO_WB55_USB_ID.application,
            dfu_address=0x08000000,
        ),
    )
}


def is_zephyr_variant(variant: BoardVariant) -> bool:
    return variant.variant == ZEPHYR_VARIANT


@dataclasses.dataclass(frozen=True, slots=True)
class ZephyrFirmware:
    filename: pathlib.Path
    """
    The compiled firmware
    """
    micropython_full_version_text: str
    """
    Example: RPI_PICO-ZEPHYR;3.4.0; MicroPython v1.28.0 on 2026-07-09;RPI_PICO-ZEPHYR
    """


def _micropython_full_version_text(
    repo_micropython: pathlib.Path,
    zephyr_board: ZephyrBoard,
) -> str:
    """
    Same as 'mpbuild/build_api.py: BuildFolder.micropython_full_version_text'
    """
    build_folder = repo_micropython / zephyr_board.build_folder_relative

    def read(filename: pathlib.Path) -> str:
        try:
            return filename.read_text()
        except FileNotFoundError as e:
            raise MpbuildZephyrException(f"Could not read: {filename}") from e

    # static const MP_DEFINE_STR_OBJ(mp_sys_version_obj, "3.4.0; " MICROPY_BANNER_NAME_AND_VERSION);
    filename_modsys_c = repo_micropython / "py" / "modsys.c"
    match = re.search(
        r'MP_DEFINE_STR_OBJ\(mp_sys_version_obj,+\s"(?P<version>.+?)"',
        read(filename_modsys_c),
    )
    if match is None:
        raise MpbuildZephyrException(f"{filename_modsys_c}: Version not found!")
    version_language = match.group("version")

    # #define MICROPY_GIT_TAG "v1.29.0-preview.515.gff2ed49367"
    filename_mpversion_h = build_folder / "genhdr" / "mpversion.h"
    defines = dict(
        re.findall(r'#define\s+(MICROPY[A-Z_]+)\s+"(\S+?)"', read(filename_mpversion_h))
    )
    try:
        git_tag = defines["MICROPY_GIT_TAG"]
        build_date = defines["MICROPY_BUILD_DATE"]
    except KeyError as e:
        raise MpbuildZephyrException(f"{filename_mpversion_h}: {e} not found!") from e

    sys_version = f"{version_language}MicroPython {git_tag} on {build_date}"
    return VERSION_IMPLEMENTATION_SEPARATOR.join(
        (zephyr_board.build_name, sys_version, zephyr_board.build_name)
    )


def _docker_cmd(
    repo_micropython: pathlib.Path,
    zephyr_board: ZephyrBoard,
) -> list[str]:
    build_folder = zephyr_board.build_folder_relative

    cmake_args = [
        f"-DCONFIG_MICROPY_USB_DEVICE_VID=0x{zephyr_board.usb_id.vendor_id:04x}",
        f"-DCONFIG_MICROPY_USB_DEVICE_PID=0x{zephyr_board.usb_id.product_id:04x}",
        # 'sys.implementation._build'. The quotes have to survive cmake 'separate_arguments()'
        f'-DEXTRA_CFLAGS=-DMICROPY_BOARD_BUILD_NAME=\\"{zephyr_board.build_name}\\"',
    ]
    extra_conf = zephyr_board.extra_files(".conf")
    if extra_conf is not None:
        cmake_args.append(f"-DEXTRA_CONF_FILE={extra_conf}")
    extra_overlay = zephyr_board.extra_files(".overlay")
    if extra_overlay is not None:
        cmake_args.append(f"-DEXTRA_DTC_OVERLAY_FILE={extra_overlay}")

    def quote(arg: str) -> str:
        return "'" + arg.replace("'", "'\\''") + "'"

    commands = [
        "git submodule update --init lib/micropython-lib",
        "make -C mpy-cross",
        " ".join(
            [
                "west build -p auto",
                f"-b {zephyr_board.zephyr_board}",
                f"-d {build_folder}",
                "ports/zephyr",
                "--",
                *[quote(a) for a in cmake_args],
            ]
        ),
    ]
    if zephyr_board.dfu_address is not None:
        commands.append(
            f"python3 tools/dfu.py -b 0x{zephyr_board.dfu_address:08x}:{build_folder}/zephyr/zephyr.bin {build_folder}/firmware.dfu"
        )

    return [
        "docker",
        "run",
        "--rm",
        f"--volume={repo_micropython}:{repo_micropython}",
        f"--volume={DIRECTORY_BOARDS}:{DIRECTORY_BOARDS}:ro",
        f"--workdir={repo_micropython}",
        f"--user={os.getuid()}:{os.getgid()}",
        "--env=HOME=/tmp",
        ZEPHYR_BUILD_CONTAINER,
        "bash",
        "-c",
        " && ".join(commands),
    ]


def _ensure_build_container(*, f: typing.TextIO) -> None:
    """
    The image is not published on docker hub.
    If it is missing, build it from the 'Dockerfile' next to this file.
    This takes some minutes and only happens once on a machine.
    """
    proc_inspect = subprocess.run(
        ["docker", "image", "inspect", ZEPHYR_BUILD_CONTAINER],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if proc_inspect.returncode == 0:
        return

    args = [
        "docker",
        "build",
        f"--build-arg=ZEPHYR_VERSION={ZEPHYR_VERSION}",
        f"--tag={ZEPHYR_BUILD_CONTAINER}",
        str(DIRECTORY_DOCKERFILE),
    ]
    logger.info(f"Docker image '{ZEPHYR_BUILD_CONTAINER}' missing: Building it...")
    begin_s = time.monotonic()
    f.write(f"Docker image '{ZEPHYR_BUILD_CONTAINER}' missing: Building it\n")
    f.write(f"{subprocess.list2cmdline(args)}\n\n\n")
    f.flush()
    proc = subprocess.run(
        args,
        check=False,
        text=True,
        stdout=f,
        stderr=subprocess.STDOUT,
    )
    f.write(f"\n\nreturncode={proc.returncode}\n")
    f.write(f"duration={time.monotonic() - begin_s:0.3f}s\n\n\n")
    f.flush()
    if proc.returncode != 0:
        raise MpbuildZephyrException(
            f"Failed to build docker image '{ZEPHYR_BUILD_CONTAINER}': returncode={proc.returncode}. See {f.name}"
        )


def build_zephyr(
    *,
    logfile: pathlib.Path,
    repo_micropython: pathlib.Path,
    variant: BoardVariant,
) -> ZephyrFirmware:
    """
    Build the zephyr firmware and write the docker output to 'logfile'.
    """
    assert isinstance(logfile, pathlib.Path)
    assert isinstance(repo_micropython, pathlib.Path)
    assert isinstance(variant, BoardVariant)
    assert is_zephyr_variant(variant), variant

    try:
        zephyr_board = ZEPHYR_BOARDS[variant.board]
    except KeyError as e:
        raise MpbuildZephyrException(
            f"Board '{variant.board}' not supported for variant '{ZEPHYR_VARIANT}'. Supported boards: {sorted(ZEPHYR_BOARDS)}"
        ) from e

    args = _docker_cmd(repo_micropython=repo_micropython, zephyr_board=zephyr_board)
    logger.debug(f"Calling: {args}")

    with logfile.open("w") as f:
        _ensure_build_container(f=f)

        begin_s = time.monotonic()
        f.write(f"cd {repo_micropython}\n")
        f.write(f"{subprocess.list2cmdline(args)}\n\n\n")
        f.flush()
        proc = subprocess.run(
            args,
            cwd=repo_micropython,
            check=False,
            text=True,
            stdout=f,
            stderr=subprocess.STDOUT,
        )
        f.write(f"\n\nreturncode={proc.returncode}\n")
        f.write(f"duration={time.monotonic() - begin_s:0.3f}s\n")

    if proc.returncode != 0:
        raise MpbuildZephyrException(
            f"Failed to build {variant.name_normalized}: returncode={proc.returncode}. See {logfile}"
        )

    build_folder = repo_micropython / zephyr_board.build_folder_relative
    if zephyr_board.dfu_address is None:
        filename = build_folder / "zephyr" / "zephyr.uf2"
    else:
        filename = build_folder / "firmware.dfu"
    if not filename.is_file():
        raise MpbuildZephyrException(
            f"The firmware for {variant.name_normalized} was not found: {filename}"
        )

    return ZephyrFirmware(
        filename=filename,
        micropython_full_version_text=_micropython_full_version_text(
            repo_micropython=repo_micropython,
            zephyr_board=zephyr_board,
        ),
    )
