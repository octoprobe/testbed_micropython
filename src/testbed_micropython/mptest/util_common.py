"""
These methods may be used by
testbed_showcase and testbed_micropython
"""

from __future__ import annotations

import dataclasses
import logging
import os
import pathlib
import sys
import time
import typing

from git_cached_repo.git_cached_repo import CachedGitRepo
from mpremote.transport import TransportExecError  # type: ignore
from octoprobe.lib_mpremote import ExceptionTransport, MpRemote
from octoprobe.lib_tentacle import TentacleBase
from octoprobe.lib_tentacle_dut import TentacleDut
from octoprobe.util_baseclasses import (
    OctoprobeTestException,
    assert_micropython_repo,
)
from octoprobe.util_pyudev import UDEV_POLLER_LAZY

from testbed_micropython.testcollection.testrun_specs import TestRun

from ..constants import is_url
from ..testcollection.constants import ENV_PYTHONUNBUFFERED, MICROPYTHON_DIRECTORY_TESTS
from ..util_subprocess_tentacle import tentacle_subprocess_run

if typing.TYPE_CHECKING:
    from ..testcollection.testrun_specs import TestArgs

logger = logging.getLogger(__name__)


@dataclasses.dataclass
class ArgsMpTest:
    micropython_tests: str
    """
    A git_ref or a directory path.
    """

    def clone_git_micropython_tests(
        self, directory_git_cache: pathlib.Path
    ) -> pathlib.Path:
        """
        We have to clone the micropython git repo and use the tests from the subfolder "test".
        """
        if is_url(self.micropython_tests):
            # 'self.micropython_tests' is a url pointing to a git rep
            git_repo = CachedGitRepo(
                directory_cache=directory_git_cache,
                git_spec=self.micropython_tests,
                prefix="tests_",
            )
            git_repo.clone(git_clean=False)

            _directory = git_repo.directory_git_work_repo
        else:
            # 'self.micropython_tests' is a filename.
            _directory = pathlib.Path(self.micropython_tests).expanduser().resolve()
            assert_micropython_repo(_directory)
            if not _directory.is_dir():
                raise ValueError(
                    f"parameter '{self.micropython_tests}': Directory does not exist: {_directory}"
                )

        # Avoid hanger in run-perfbench.py/run-tests.py
        # un_monkey_patch()

        return _directory


def mip_install(
    testargs: TestArgs,
    tentacle: TentacleBase,
    serial_port: str,
    mip_package: str,
    testrun: TestRun,
) -> None:
    assert testargs.__class__.__name__ == "TestArgs"
    assert isinstance(tentacle, TentacleBase)
    assert isinstance(serial_port, str)
    assert isinstance(mip_package, str)
    assert isinstance(testrun, TestRun)
    # if False:
    # Using internal mp_remote connection
    # logger.info(f"{tentacle.dut.label}: mip install {mip_package}")
    # tentacle.dut.mp_remote.mip_install_package(mip_package)
    # return

    # Using external mpremote mip install
    args = [
        sys.executable,
        "-m",
        "mpremote",
        "connect",
        serial_port,
        "mip",
        "install",
        mip_package,
    ]
    tentacle_subprocess_run(
        args=args,
        cwd=testargs.repo_micropython_tests / MICROPYTHON_DIRECTORY_TESTS,
        testrun=testrun,
        env=ENV_PYTHONUNBUFFERED,
        logfile=testargs.testresults_directory(
            f"mip_install_{mip_package}.txt"
        ).filename,
        timeout_s=60.0,
    )


def copy_certificates(dut: TentacleDut, src: pathlib.Path) -> None:
    assert isinstance(dut, TentacleDut)
    assert isinstance(src, pathlib.Path)

    dut.mp_remote.set_rtc()

    for certificate in list(src.glob("*.der")) + list(src.glob("*.pem")):
        logger.info(f"{dut.label}: copy_certificates(): {certificate.name}")
        cp_self_healing(mp_remote=dut.mp_remote, label=dut.label, src=certificate)


def cp_self_healing(mp_remote: MpRemote, label: str, src: pathlib.Path) -> None:
    """
    Copy 'src' into the root of the DUT filesystem.

    'mpremote cp' first hashes the file on the DUT to skip identical files.
    If this file is corrupt, the DUT raises for example 'OSError: 84'
    (LFS_ERR_CORRUPT of littlefs). mpremote does not know this errno and
    aborts instead of overwriting the file: The test would fail on every
    testrun till the filesystem gets repaired manually.

    Self-healing: Remove the corrupt file and copy it again.
    """
    assert isinstance(mp_remote, MpRemote)
    assert isinstance(label, str)
    assert isinstance(src, pathlib.Path)

    try:
        mp_remote.cp(src, ":")
        return
    except TransportExecError as e:
        if "OSError" not in e.error_output:
            raise
        logger.warning(
            f"{label}: cp {src.name}: Filesystem error on DUT, probably a corrupt file: {e!r}. Removing the file and copying again."
        )

    mp_remote.exec_raw(f"import os\nos.remove({src.name!r})")
    mp_remote.cp(src, ":")
    logger.info(f"{label}: cp {src.name}: Self-healing succeeded.")


def init_wlan(dut: TentacleDut) -> None:
    wlan_ssid = os.environ["WLAN_SSID"]
    wlan_key = os.environ["WLAN_PASS"]
    logger.info(f"{dut.label}: Try to connect to WLAN_SSID '{wlan_ssid}'")

    cmd = f"""
import machine, network, time
wlan = network.WLAN()
wlan.active(1)
# wlan.config(txpower=5)
wlan.connect('{wlan_ssid}', '{wlan_key}')

begin_ms = time.ticks_ms()
while not wlan.isconnected():
    machine.idle()

connect_duration_ms = time.ticks_diff(time.ticks_ms(), begin_ms)
config = wlan.ifconfig()
"""
    retry = 0
    while True:
        retry += 1
        begin_s = time.monotonic()
        try:
            dut.mp_remote.exec_raw(cmd, timeout=20)
        except (TimeoutError, ExceptionTransport) as e:
            duration_s = time.monotonic() - begin_s
            msg = f"retry {retry}: Timeout after {duration_s:0.1f}s while connecting to WLAN_SSID '{wlan_ssid}'"
            logger.debug(msg, exc_info=e)
            if retry >= 5:
                raise OctoprobeTestException(msg) from e
            logger.warning(msg)
            dut.dut_power_cycle(udev=UDEV_POLLER_LAZY.udev_poller)
            continue

        break

    config = dut.mp_remote.read_list("config")
    # Example config: ('192.168.1.160', '255.255.255.0', '192.168.1.1', '192.168.1.1')
    connect_duration_s = dut.mp_remote.read_int("connect_duration_ms") / 1000.0
    logger.info(f"WLAN {connect_duration_s=:0.1f} {config=}")
