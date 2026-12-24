from __future__ import annotations

import dataclasses
import logging
import os
import pathlib
import shutil
import sys

from git_cached_repo.git_cached_repo import CachedGitRepo
from octoprobe.util_constants import relative_cwd
from octoprobe.util_subprocess import SubprocessExitCodeException, subprocess_run

from testbed_micropython import constants

from ..constants import EnumFut
from ..mpbuild import build_api
from ..testcollection.baseclasses_spec import TentacleVariant
from ..testcollection.constants import (
    ENV_MICROPYTHON_TESTS,
    TIMEOUT_FLASH_S,
)
from ..testcollection.testrun_specs import (
    TestArgs,
    TestRun,
    TestRunSpec,
)
from ..util_multiprocessing import EVENTLOGCALLBACK
from ..util_subprocess_tentacle import tentacle_subprocess_run

logger = logging.getLogger(__name__)

# bree: git submodule update --init lib/berkeley-db-1.xx
NATMOD_LIBS = ("btree", "deflate", "framebuf", "heapq", "random", "re")

TIMEOUT_DOCKER_PULL_S = 60 * 60.0


@dataclasses.dataclass(frozen=True, slots=True)
class Arch:
    arch: str
    container: str
    extra_args: str = ""
    pyelftools_patch: bool = True


# Container names have been copied from: mpbuild/build.py
ARCHS = [
    Arch(
        arch="armv6m",
        container=build_api.ARM_BUILD_CONTAINER,
        extra_args="LINK_RUNTIME=1",
    ),
    Arch(
        arch="armv7m",
        container=build_api.ARM_BUILD_CONTAINER,
    ),
    Arch(
        arch="armv7emsp",
        container=build_api.ARM_BUILD_CONTAINER,
    ),
    Arch(
        arch="armv7emdp",
        container=build_api.ARM_BUILD_CONTAINER,
    ),
    Arch(
        arch="rv32imc",
        container="micropython/build-micropython-rp2350riscv",
        extra_args="CROSS=riscv32-unknown-elf-",
    ),
    Arch(
        arch="xtensa",
        container="larsks/esp-open-sdk",  # micropython/build-micropython-esp8266
    ),
    Arch(
        arch="xtensawin",
        container=build_api.ESP32_BUILD_CONTAINER,
    ),
]


class NatmodContainers:
    """
    The containers are missing some python libraries.
    We clone the missing libraries and add then to PYTHONPATH
    """

    PYLIBS = [
        ("pyelftools", "https://github.com/eliben/pyelftools.git@v0.32"),
        ("ar", "https://github.com/vidstige/ar.git@v1.0.0"),
    ]
    GIT_CACHE_SUBDIR = "natmodtests_pylibs"
    DIRECTORY_PYLIBS = constants.DIRECTORY_GIT_CACHE / GIT_CACHE_SUBDIR

    def __init__(self) -> None:
        self.clones_repos: dict[str, pathlib.Path] = {}
        "We remember the repos which have already been clones."

    def clone_python_libs(self) -> None:
        shutil.rmtree(self.DIRECTORY_PYLIBS, ignore_errors=True)
        for pylib, pylib_git_spec in self.PYLIBS:
            git_repo = CachedGitRepo(
                directory_cache=constants.DIRECTORY_GIT_CACHE,
                git_spec=pylib_git_spec,
                subdir=self.GIT_CACHE_SUBDIR,
                prefix="",
            )
            if pylib in self.clones_repos:
                continue
            git_repo.clone(git_clean=False)
            self.clones_repos[pylib] = git_repo.directory_git_work_repo

        for example, directory_repo in self.clones_repos.items():
            assert directory_repo.parent == self.DIRECTORY_PYLIBS, (
                example,
                directory_repo,
            )

    @property
    def docker_args_ext(self) -> list[str]:
        pythonpath = ":".join(str(d) for d in self.clones_repos.values())

        return [
            f"--volume={natmod_containers.DIRECTORY_PYLIBS}:{natmod_containers.DIRECTORY_PYLIBS}",
            f"--env=PYTHONPATH={pythonpath}",
        ]


natmod_containers = NatmodContainers()


def docker_pull_if_missing(*, container: str, directory_logs: pathlib.Path) -> None:
    """
    Pull the docker image if it is not available locally.

    'docker run' would pull a missing image implicitly. However, some images are
    several GBytes: The pull would exceed the timeout of the compilation, and
    docker discards an interrupted pull. So every retry would fail too.
    """
    assert isinstance(container, str)
    assert isinstance(directory_logs, pathlib.Path)

    try:
        subprocess_run(
            args=["/usr/bin/docker", "image", "inspect", "--format={{.Id}}", container],
            cwd=pathlib.Path.cwd(),
        )
        return
    except SubprocessExitCodeException:
        logger.info(f"Docker image '{container}' missing: Pulling it...")

    container_filename = container.replace("/", "_").replace(":", "_")
    subprocess_run(
        args=["/usr/bin/docker", "pull", container],
        cwd=pathlib.Path.cwd(),
        logfile=directory_logs / f"docker_pull_{container_filename}.txt",
        timeout_s=TIMEOUT_DOCKER_PULL_S,
    )


class NatmodExamples:
    def __init__(self) -> None:
        self.compiled = False

    def compile_all(
        self,
        repo_micropython_tests: pathlib.Path,
        directory_mpbuild_artifacts: pathlib.Path,
    ) -> None:
        if self.compiled:
            return
        self.compiled = True
        natmod_containers.clone_python_libs()
        directory_natmodtests = directory_mpbuild_artifacts / "compile_natmodtests"

        logfile = directory_natmodtests / "submodule_checkout.txt"
        args = [
            "git",
            "submodule",
            "update",
            "--init",
            "lib/berkeley-db-1.xx",
        ]
        subprocess_run(
            args=args,
            cwd=repo_micropython_tests,
            logfile=logfile,
            timeout_s=300.0,
        )

        for container in sorted({arch.container for arch in ARCHS}):
            docker_pull_if_missing(
                container=container,
                directory_logs=directory_natmodtests,
            )

        for example in NATMOD_LIBS:
            for arch in ARCHS:
                args_extra: list[str] = []
                opt_extra = ""
                if arch.pyelftools_patch:
                    args_extra = natmod_containers.docker_args_ext

                arg_trace = "--trace"
                arg_trace = ""
                args = [
                    "/usr/bin/docker",
                    "run",
                    "--rm",
                    f"--volume={repo_micropython_tests}:{repo_micropython_tests}",
                    *args_extra,
                    f"--user={os.getuid()}:{os.getgid()}",
                    arch.container,
                    "bash",
                    "-c",
                    f"{opt_extra} make {arg_trace} --always-make -C {repo_micropython_tests}/examples/natmod/{example} ARCH={arch.arch} {arch.extra_args}",
                ]
                logfile = (
                    directory_natmodtests / f"natmodtest-{arch.arch}-{example}.txt"
                )
                logger.info(
                    f"compile '{example}' for '{arch.arch}'. Logfile: {logfile}"
                )

                try:
                    subprocess_run(
                        args=args,
                        cwd=repo_micropython_tests,
                        logfile=logfile,
                        timeout_s=300.0,
                    )
                except SubprocessExitCodeException as e:
                    logger.error(f"compile '{example}' for '{arch.arch}' failed: {e}")

                shutil.rmtree(
                    repo_micropython_tests / example / "build", ignore_errors=True
                )


NATMOD_EXAMPLES = NatmodExamples()


class TestRunRunTests(TestRun):
    """
    This tests runs: run-natmodtests.py

    https://github.com/micropython/micropython/blob/master/tests/README.md
    https://github.com/micropython/micropython/blob/master/tests/run-natmodtests.py
    """

    def test(self, testargs: TestArgs) -> None:
        assert isinstance(self.tentacle_variant, TentacleVariant)
        tentacle = self.tentacle_variant.tentacle
        tentacle_spec = tentacle.tentacle_spec
        assert tentacle_spec.mcu_config is not None

        self.skip_missing_support_native()
        self.skip_missing_support_mpy()

        # Work out which tests can be run.
        tests_extmod_dir = testargs.repo_micropython_tests / "tests" / "extmod"
        tests_natmod = [
            f"extmod/{file.name}"
            for file in tests_extmod_dir.glob("*.py")
            if file.stem.startswith(NATMOD_LIBS)
        ]

        # Run tests
        logfile = testargs.testresults_directory("testresults.txt").filename
        EVENTLOGCALLBACK.log(msg=f"Logfile: {relative_cwd(logfile)}")
        args = [
            sys.executable,
            *self.testrun_spec.command,
            f"--result-dir={testargs.testresults_directory.directory_test}",
            f"--test-instance=port:{tentacle.dut.get_tty()}",
        ] + tests_natmod
        tentacle_subprocess_run(
            args=args,
            cwd=testargs.repo_micropython_tests / "tests",
            testrun=self,
            logfile=logfile,
            env=ENV_MICROPYTHON_TESTS,
            timeout_s=self.timeout_s,
            # TODO: Remove the following line as soon returncode of 'run-multitest.py' is fixed.
            success_returncodes=[0, 1],
        )


TESTRUNSPEC_RUN_NATMODTESTS = TestRunSpec(
    label="RUN-NATMODTESTS",
    label_intuitive="run-natmodtests.py",
    label_order="c_g",
    helptext="Run tests using native modules in external .mpy files",
    command=["run-natmodtests.py"],
    required_fut=EnumFut.FUT_MCU_ONLY,
    requires_reference_tentacle=False,
    testrun_class=TestRunRunTests,
    timeout_s=2 * 60.0 + TIMEOUT_FLASH_S,
)
