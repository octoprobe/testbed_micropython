from __future__ import annotations

import abc
import contextlib
import dataclasses
import logging
import pathlib
import sys
import typing
from collections.abc import Iterator

from octoprobe import util_constants_uart_flakiness
from octoprobe.util_baseclasses import OctoprobeTestSkipException
from octoprobe.util_micropython_boards import VARIANT_SEPARATOR
from octoprobe.util_pytest.util_resultdir import ResultsDir

from .. import constants
from ..tentacle_spec import TentacleMicropython
from ..testcollection.baseclasses_spec import (
    ConnectedTentacles,
    TentacleSpecVariant,
    TentacleSpecVariants,
    TentacleVariant,
    TestRole,
)
from ..testcollection.constants import (
    DELIMITER_TENTACLE,
    DELIMITER_TESTROLE,
    DELIMITER_TESTRUN,
    MICROPYTHON_DIRECTORY_TESTS,
)

logger = logging.getLogger(__name__)


@dataclasses.dataclass(repr=True, slots=True)
class TestArgs:
    testresults_directory: ResultsDir
    repo_micropython_tests: pathlib.Path

    def __post_init__(self) -> None:
        # assert isinstance(self.testresults_directory, ResultsDir)
        assert isinstance(self.repo_micropython_tests, pathlib.Path)


@dataclasses.dataclass(slots=True, repr=True)
class TestRun:
    testrun_spec: TestRunSpec
    tentacle_variant: TentacleVariant
    """
    This includes
    * tentacle
    * variant
    * role
    """
    tentacle_reference: TentacleMicropython | None
    """
    This is only set if subclass of 'class TestRunReference()' respective 'testrun_spec.requires_reference_tentacle'.
    """
    flash_skip: bool

    def __post_init__(self) -> None:
        assert isinstance(self.testrun_spec, TestRunSpec)
        assert isinstance(self.tentacle_variant, TentacleVariant)
        assert isinstance(self.tentacle_reference, TentacleMicropython | None)
        if self.testrun_spec.requires_reference_tentacle:
            assert self.tentacle_reference is not None
        else:
            self.tentacle_reference = None
        assert isinstance(self.flash_skip, bool)
        if self.tentacle_reference is not None:
            assert type(self.tentacle_variant.tentacle) is type(self.tentacle_reference)

            assert (
                self.tentacle_variant.tentacle.tentacle_spec != self.tentacle_reference
            )

    def mark_as_done(self) -> None:
        self.testrun_spec.mark_as_done(testrun=self)

    def connect_mpremote(self, connect: bool) -> None:
        if not util_constants_uart_flakiness.PICO_INFRA_CONNECT_DURING_TEST:
            for tentacle in self.tentacles:
                if connect:
                    tentacle.infra.load_base_code_if_needed()
                else:
                    tentacle.infra.mp_remote_close()

    @property
    def requires_reference_tentacle(self) -> bool:
        return self.testrun_spec.requires_reference_tentacle

    @property
    def timeout_s(self) -> float:
        return self.testrun_spec.timeout_s

    @abc.abstractmethod
    def test(self, testargs: TestArgs) -> None: ...

    def test_outer(
        self,
        testargs: TestArgs,
        debug_skip_tests: bool,
        debug_fast_fake_tests: bool,
    ) -> None:
        if debug_skip_tests:
            logger.info("debug_skip_tests: Skip test!")
            return
        if debug_fast_fake_tests:
            self._fast_fake_test(testargs=testargs)
            return

        self.test(testargs=testargs)

    def testid_idx0(self, idx0: int) -> str:
        """
        Example: run-perfbench.py,a@2d2d-RPI_PICO2-RISCV_GENERIC
        This is the unique id of the testrun.
        """
        return "".join(
            [
                self.label_testrun,
                DELIMITER_TENTACLE,
                self.tentacle_variant_role_text,
                DELIMITER_TESTRUN,
                self.tentacle_variant.testrun_idx_text(idx0=idx0),
            ]
        )

    @property
    def label_testrun(self) -> str:
        """
        Example: 'RUN-TESTS_EXTMOD_HARDWARE'
        """
        return f"{self.testrun_spec.label}"

    @property
    def testid(self) -> str:
        """
        Example: run-perfbench.py,a@2d2d-RPI_PICO2-RISCV_GENERIC
        This is the unique id of the testrun.
        """
        return "".join(
            [
                self.label_testrun,
                DELIMITER_TENTACLE,
                self.tentacle_variant_role_text,
            ]
        )

    @property
    def tentacles(self) -> list[TentacleMicropython]:
        _tentacles = [self.tentacle_variant.tentacle]
        if self.tentacle_reference is not None:
            _tentacles.append(self.tentacle_reference)
        return _tentacles

    @property
    @contextlib.contextmanager
    def active_led_on(self) -> typing.Generator[typing.Any]:
        """
        Turn active leds on during the test
        """
        try:
            for t in self.tentacles:
                t.infra.switches.led_active = True

            self.connect_mpremote(connect=False)
            yield
        finally:
            self.connect_mpremote(connect=True)
            for t in self.tentacles:
                t.infra.switches.led_active = False
            self.connect_mpremote(connect=False)

    @property
    def tentacle_variant_text(self) -> str:
        """
        For example: 5f2c-RPI_PICO_W-unknown
        """
        text = self.tentacle_variant.tentacle.label_short
        if self.tentacle_variant.variant != "":
            text += VARIANT_SEPARATOR + self.tentacle_variant.variant
        return text

    @property
    def tentacle_variant_role_text(self) -> str:
        """
        For example: 5f2c-RPI_PICO_W-unknown-first
        """
        text = self.tentacle_variant_text
        if self.testrun_spec.requires_reference_tentacle:
            text += DELIMITER_TESTROLE + self.tentacle_variant.role.value
        return text

    @property
    def firmware_already_flashed(self) -> bool:
        if self.flash_skip:
            return True

        tentacle_variant = self.tentacle_variant
        tentacle_state = tentacle_variant.tentacle.tentacle_state
        if not tentacle_state.has_firmware_spec:
            # We do not have a firmware_spec, thus the tentacle hast not been flashed yet
            return False

        a = tentacle_variant.board_variant
        b = tentacle_variant.tentacle.tentacle_state.firmware_spec.board_variant.name_normalized
        assert isinstance(a, str)
        assert isinstance(b, str)
        return a == b

    @property
    def debug_text(self) -> str:
        return (
            f"TestRun({self.testrun_spec.label}, {self.tentacle_variant.board_variant})"
        )
        # return self.testid

    def pytest_print(self, indent: int, file: typing.TextIO) -> None:
        # print(indent * "  " + f"{self!r}", file=file)
        print(indent * "  " + f"{self.debug_text} / {self.testid}", file=file)

    @staticmethod
    def alphabetical_sorter(testruns: list[TestRun]) -> list[TestRun]:
        def f(testrun: TestRun) -> str:
            return testrun.testid

        return sorted(testruns, key=f)

    @staticmethod
    def priority_sorter(
        testruns: list[TestRun],
        connected_tentacles: ConnectedTentacles,
    ) -> list[TestRun]:
        """
        Order by priority.
        In the list, the first element has the highest priority.
        """

        def priority(testrun: TestRun) -> tuple[int, int, int, str]:
            build_variants = len(
                testrun.tentacle_variant.tentacle.tentacle_spec.build_variants
            )

            priorities = (
                -testrun.testrun_spec.priority,
                # The more variants to compile, the higher the priority
                -build_variants,
                # To minimize reflashing, order by variant
                -testrun.firmware_already_flashed,
                # Finally, alphabetical order desc
                testrun.testid,
            )
            return priorities

        return sorted(testruns, key=priority)

    def skip_if_no_filesystem(self) -> None:
        dut = self.tentacle_variant.tentacle.dut

        filesystem_present = dut.mpremote_success("import os; os.listdir('/')")
        if not filesystem_present:
            raise OctoprobeTestSkipException("No filesystem")

    def skip_missing_support_native(self) -> None:
        mp_remote = self.tentacle_variant.tentacle.dut.mp_remote
        # The following line assumes that 'sys' is already imported.
        mp_remote.exec_raw("import sys")
        support_native = mp_remote.read_bool(
            "bool(getattr(sys.implementation, '_mpy', 0) >> 10)"
        )
        if not support_native:
            raise OctoprobeTestSkipException("Board does not support native code!")

    def skip_missing_support_mpy(self) -> None:
        mp_remote = self.tentacle_variant.tentacle.dut.mp_remote
        mp_remote.exec_raw("import sys")
        # The following line assumes that 'sys' is already imported.
        support_mpy = mp_remote.read_bool("hasattr(sys.implementation, '_mpy')")
        if not support_mpy:
            raise OctoprobeTestSkipException("Board does not support mpy!")

    def _fast_fake_test(self, testargs: TestArgs) -> bool:
        """
        If given on the command line: --debug-fast-fake-tests
        The fastest possible test will be executed.
        """
        from ..util_subprocess_tentacle import tentacle_subprocess_run

        testrunner = "run-tests.py"
        testfile = "basics/andor.py"
        logger.info(
            f"debug_fast_fake_tests: Run fast fake test '{testrunner} {testfile}'!"
        )

        tentacle_variant = self.tentacle_variant
        assert isinstance(tentacle_variant, TentacleSpecVariant)
        tentacle = tentacle_variant.tentacle
        serial_port = tentacle.dut.get_tty()

        args = [
            sys.executable,
            testrunner,
            f"--result-dir={testargs.testresults_directory.directory_test}",
            f"--test-instance=port:{serial_port}",
            "--jobs=1",
            testfile,
        ]
        logfile = testargs.testresults_directory("testresults.txt").filename
        env = None
        tentacle_subprocess_run(
            args=args,
            cwd=testargs.repo_micropython_tests / MICROPYTHON_DIRECTORY_TESTS,
            env=env,
            testrun=self,
            # logfile=testresults_directory(f"run-tests-{test_dir}.txt").filename,
            logfile=logfile,
            timeout_s=self.timeout_s,
            # TODO: Remove the following line as soon returncode of 'run-multitest.py' is fixed.
            success_returncodes=[0, 1],
        )
        return True


@dataclasses.dataclass(slots=True, order=True)
class TestRunSpec:
    """
    Tentacle_WLA_STA connects to Tentacle_WLAN_AP.
    Two tentacles connect to an AP and communicate together.

    Every tentacle has to be tested against two other tentacles. Once as fist, and once as second.
    """

    label: str
    """
    Example: RUN-TESTS_EXTMOD_HARDWARE
    """
    label_intuitive: str
    """
    Example: run-tests.py -d extmod_hardware
    """
    label_order: str
    """
    Example: g_multi_net

    Just some text which may be used to order the groups
    """
    helptext: str
    command: list[str]
    required_fut: constants.EnumFut
    timeout_s: float
    testrun_class: type[TestRun]
    tsvs_todo: TentacleSpecVariants = dataclasses.field(
        default_factory=TentacleSpecVariants
    )
    tsvs_total_count: int = -1
    requires_reference_tentacle: bool = False
    priority: int = 0
    """
    priority for the test scheduler.
    0: low
    10: high
    """

    def __post_init__(self) -> None:
        assert isinstance(self.label, str)
        assert isinstance(self.helptext, str)
        assert isinstance(self.command, list)
        assert isinstance(self.required_fut, constants.EnumFut)
        assert isinstance(self.requires_reference_tentacle, bool)
        assert isinstance(self.timeout_s, float)
        assert isinstance(self.testrun_class, type(TestRun))
        assert isinstance(self.tsvs_todo, TentacleSpecVariants)

    @property
    def command_executable(self) -> str:
        return self.command[0]

    @property
    def command_args(self) -> list[str]:
        return self.command[1:]

    def assign_tentacles(
        self,
        tentacles: ConnectedTentacles,
        flash_skip: bool,
    ) -> None:
        """
        Assign tentacle-variants (board-variants) to be tested.
        """
        assert isinstance(tentacles, ConnectedTentacles)
        from .baseclasses_spec import TentacleSpecsMicropython

        tentacle_specs: TentacleSpecsMicropython = TentacleSpecsMicropython(
            {x.tentacle_spec for x in tentacles}
        )
        selected_tentacles_specs = tentacle_specs.get_by_fut(self.required_fut)

        roles = [TestRole.ROLE_INSTANCE0]
        if self.requires_reference_tentacle:
            roles = [TestRole.ROLE_INSTANCE0, TestRole.ROLE_INSTANCE1]

        self.tsvs_todo = selected_tentacles_specs.get_tsvs(
            roles=roles,
            flash_skip=flash_skip,
            variants_required=tentacles.variants_required,
        )
        self.tsvs_total_count = len(self.tsvs_todo)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.label} {self.command_args})"

    def mark_as_done(self, testrun: TestRun) -> None:
        assert isinstance(testrun, TestRun)

        for tsvs in self.tsvs_todo:
            if tsvs.equals(testrun.tentacle_variant):
                self.tsvs_todo.remove(tsvs)
                return

        logger.warning(f"testrun not found: '{testrun.testrun_spec.label}")

    @property
    def tests_todo(self) -> int:
        return len(self.tsvs_todo)

    def generate(
        self,
        available_tentacles: list[TentacleMicropython],
        firmwares_built: set[str] | None,
        flash_skip: bool,
        tentacle_reference: TentacleMicropython | None,
    ) -> Iterator[TestRun]:
        if self.requires_reference_tentacle:
            if tentacle_reference is None:
                logger.warning(
                    f"{self.label}: tentacle_reference '{tentacle_reference}' not specified/found!"
                )
            if tentacle_reference not in available_tentacles:
                available_tentacles_text = ",".join(
                    [t.label_short for t in available_tentacles]
                )
                logger.warning(
                    f"{self.label}: tentacle_reference '{tentacle_reference}' not in in available_tentacles '{available_tentacles_text}'!"
                )
                return

        for tentacle in available_tentacles:
            for tsv in self.tsvs_todo:
                if firmwares_built is not None:
                    if tsv.board_variant not in firmwares_built:
                        continue

                if tsv.board == tentacle.tentacle_spec.board:
                    tentacle_variant = TentacleVariant(
                        tentacle=tentacle,
                        variant=tsv.variant,
                        role=tsv.role,
                    )
                    if self.requires_reference_tentacle:
                        if tentacle_reference is None:
                            # There is no reference: Skip test
                            continue
                        if (
                            tentacle_variant.tentacle.label_short
                            == tentacle_reference.label_short
                        ):
                            # A tentacle can not be its reference
                            continue

                    yield self.testrun_class(
                        testrun_spec=self,
                        tentacle_variant=tentacle_variant,
                        tentacle_reference=tentacle_reference,
                        flash_skip=flash_skip,
                    )

    def pytest_print(self, indent: int, file: typing.TextIO) -> None:
        for tsv in self.tsvs_todo:
            print(indent * "  " + repr(tsv), file=file)


class DictTestRunSpecs(dict[str, TestRunSpec]):
    """
    All TestRunSpecs, indexed by their label.
    Example key: RUN-TESTS_EXTMOD_HARDWARE
    """

    @staticmethod
    def factory(*, testrun_specs: list[TestRunSpec]) -> DictTestRunSpecs:
        d = DictTestRunSpecs({s.label: s for s in testrun_specs})
        assert len(d) == len(testrun_specs), "Duplicate TestRunSpec labels!"
        return d

    @property
    def labels_text(self) -> str:
        """
        Example: RUN-FLASH_FORMAT,RUN-NATMODTESTS,...
        """
        return ",".join(sorted(self.keys()))

    @typing.overload
    def get_testrunspec(
        self, *, label: str, mandatory: typing.Literal[True]
    ) -> TestRunSpec: ...

    @typing.overload
    def get_testrunspec(
        self, *, label: str, mandatory: typing.Literal[False]
    ) -> TestRunSpec | None: ...

    def get_testrunspec(self, *, label: str, mandatory: bool) -> TestRunSpec | None:
        """
        mandatory=True: Raise ValueError if 'label' is unknown.
        mandatory=False: Return None if 'label' is unknown.
          This may happen for reports written by older versions.
        """
        testrun_spec = self.get(label, None)
        if testrun_spec is None and mandatory:
            raise ValueError(
                f"Test '{label}' not found. Valid tests are {self.labels_text}"
            )
        return testrun_spec
