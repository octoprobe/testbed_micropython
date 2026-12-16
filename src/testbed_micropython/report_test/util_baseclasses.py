from __future__ import annotations

import dataclasses
import enum
import json
import pathlib
import typing
from datetime import datetime

from dominate import tags
from git_cached_repo.git_cached_repo import GitMetadata, GitSpec, MetadataGitCommand
from octoprobe.util_constants import DELIMITER_SERIAL_BOARD, DirectoryTag

from ..pr_check import util_github
from ..testcollection.constants import MICROPYTHON_DIRECTORY_TESTS
from ..testcollection.testrun_specs import TestRunSpec
from . import util_constants
from .util_html import link


class EnumTopic(enum.StrEnum):
    TEST_OUTCOME = "Test outcome"
    TEST_RUN = "Test run"


@dataclasses.dataclass(frozen=True, slots=True)
class OutcomeSpec:
    term: str
    """
    Example: 'passed', 'flaky'
    This is the value of the 'Outcome' StrEnum.
    """
    topic: EnumTopic
    icon: str
    comment: str
    severity: int
    """
    See AggregateOutcome: The aggregated outcome is the one with the highest severity.
    """
    short: str
    """
    Example: 'pass', 'FAIL'
    """


class Outcome(enum.StrEnum):
    """
    The outcomes and their terms and icons used in the reports.
    See: https://www.octoprobe.org/testbed_micropython/design/50_reports.html#outcomes

    The value is the term: Outcome('failed') == Outcome.FAILED == 'failed'
    """

    PASSED = OutcomeSpec(
        term="passed",
        topic=EnumTopic.TEST_OUTCOME,
        icon="✅",
        comment="One or more tests passed.",
        severity=1,
        short="pass",
    )
    XFAILED = OutcomeSpec(
        term="xfailed",
        topic=EnumTopic.TEST_OUTCOME,
        icon="✅‡",
        comment="The test failed, but this was expected (xfailed list).",
        severity=0,
        short="xfailed",
    )
    FLAKY = OutcomeSpec(
        term="flaky",
        topic=EnumTopic.TEST_OUTCOME,
        icon="✅†",
        comment="Some tests passed, others failed.",
        severity=2,
        short="flaky",
    )
    FAILED = OutcomeSpec(
        term="failed",
        topic=EnumTopic.TEST_OUTCOME,
        icon="❌",
        comment="All tests failed.",
        severity=3,
        short="FAIL",
    )
    SKIPPED = OutcomeSpec(
        term="skipped",
        topic=EnumTopic.TEST_OUTCOME,
        icon="↷",
        comment="Skipped.",
        severity=0,
        short="skip",
    )
    RUN_SUCCESS = OutcomeSpec(
        term="success",
        topic=EnumTopic.TEST_RUN,
        icon="🔵",
        comment="The test could be executed successfuly. The test outcome is valid.",
        severity=0,
        short="success",
    )
    RUN_ERROR = OutcomeSpec(
        term="error",
        topic=EnumTopic.TEST_RUN,
        icon="🔴",
        comment="Test test could not be executed. For example the flashing failed. There is NO test outcome.",
        severity=4,
        short="ERROR",
    )

    _spec: OutcomeSpec

    if not typing.TYPE_CHECKING:
        # Hidden from mypy: Else 'Outcome("passed")' would require an 'OutcomeSpec'.
        def __new__(cls, spec: OutcomeSpec) -> Outcome:
            obj = str.__new__(cls, spec.term)
            obj._value_ = spec.term
            obj._spec = spec
            return obj

    @property
    def term(self) -> str:
        """
        Example: 'passed', 'flaky'
        Not called 'name' as this would shadow 'Enum.name'.
        """
        return self._spec.term

    @property
    def topic(self) -> EnumTopic:
        return self._spec.topic

    @property
    def icon(self) -> str:
        return self._spec.icon

    @property
    def comment(self) -> str:
        return self._spec.comment

    @property
    def severity(self) -> int:
        return self._spec.severity

    @property
    def short(self) -> str:
        return self._spec.short

    @property
    def html(self) -> tags.span:
        """
        The icon with a title (tooltip).
        """
        return tags.span(self.icon, title=f"{self.term}: {self.comment}")


class MergedOutcome:
    """
    See: https://www.octoprobe.org/testbed_micropython/design/50_reports.html#outcomes

    If there are multiple testruns for one test, this rule applies.

    If any outcome is xfailed, this becomes the merged outcome: an xfailed test is never flaky.
    If all outcomes equal, this becomes merged outcome.
    else: flaky.
    """

    def __init__(self, list_outcomes: list[Outcome] | None = None) -> None:
        self._outcome: Outcome | None = None
        if list_outcomes is not None:
            for outcome in list_outcomes:
                self.push(outcome)

    def push(self, outcome: Outcome) -> None:
        if outcome == Outcome.SKIPPED:
            return
        if Outcome.XFAILED in (self._outcome, outcome):
            self._outcome = Outcome.XFAILED
            return
        if self._outcome is None:
            self._outcome = outcome
            return
        if self._outcome != outcome:
            self._outcome = Outcome.FLAKY

    @property
    def outcome(self) -> Outcome:
        if self._outcome is None:
            return Outcome.SKIPPED
        return self._outcome


class AggregateOutcome:
    """
    See: https://www.octoprobe.org/testbed_micropython/design/50_reports.html#outcomes

    When testresults of many different tests and testresults are aggregated, this rule applies:

    The aggregated outcome is the worst of all outcomes.
    """

    def __init__(self, list_outcomes: list[Outcome] | None = None) -> None:
        self.outcome = Outcome.SKIPPED
        if list_outcomes is not None:
            for outcome in list_outcomes:
                self.push(outcome)

    def push(self, outcome: Outcome) -> None:
        if outcome.severity > self.outcome.severity:
            self.outcome = outcome

    @staticmethod
    def factory_merged(
        *, outcomes: typing.Iterable[tuple[typing.Hashable, Outcome]]
    ) -> Outcome:
        """
        outcomes: (key, outcome). The key identifies a test,
          for example (testid, test name). The testruns of a test share the same key.

        The outcomes of the same key are merged (MergedOutcome),
        then all merged outcomes are aggregated (AggregateOutcome).
        """
        merged: dict[typing.Hashable, MergedOutcome] = {}
        for key, outcome in outcomes:
            merged.setdefault(key, MergedOutcome()).push(outcome)
        aggregate = AggregateOutcome()
        for merged_outcome in merged.values():
            assert merged_outcome.outcome is not None
            aggregate.push(merged_outcome.outcome)
        return aggregate.outcome


@dataclasses.dataclass(slots=True)
class ResultTestOutcome:
    name: str
    """
    extmod_hardware/machine_pwm.py
    """
    outcome: str = ""
    text: str = ""


@dataclasses.dataclass
class GitRef:
    git_spec: GitSpec

    @staticmethod
    def factory(ref: str) -> GitRef:
        """
        Examples:
        https://github.com/micropython/micropython.git
        https://github.com/micropython/micropython.git~17232
        https://github.com/micropython/micropython.git@1.25.0
        https://github.com/micropython/micropython.git~17232@1.25.0
        """
        assert isinstance(ref, str)
        return GitRef(git_spec=GitSpec.parse(git_ref=ref))

    @property
    def ref(self) -> str:
        return self.git_spec.git_spec

    @property
    def url_without_git(self) -> str:
        """
        The url WITHOUT '.git'
        "https://github.com/micropython/micropython"
        """
        return self.git_spec.url_without_git

    @property
    def branch(self) -> str | None:
        "v1.25.0"
        return self.git_spec.branch

    @property
    def pr(self) -> str | None:
        "17232"
        return self.git_spec.pr

    @property
    def url_link(self) -> str:
        """
        Example:
        https://github.com/micropython/micropython/tree/master
        https://github.com/micropython/micropython/pull/17419
        """
        return self.git_spec.url_link

    @property
    def html(self) -> tags.a:
        return link(label=self.ref, href=self.url_link)

    def link(self, file: str) -> str:
        """
        Example url: https://github.com/micropython/micropython/
        Example branch: master
        Example file: tests/run-tests.py
        Return: https://github.com/micropython/micropython/tree/master/tests/run-tests.py
        """
        url_link = self.url_link
        if url_link.endswith("/"):
            return url_link + file
        return url_link + "/" + file


@dataclasses.dataclass(slots=True)
class ResultContext:
    """
    Represents 'context.json'
    The Metadata for the testresults:
    * git refs
    * 'mptest' command line parameters
    """

    testbed_name: str = ""
    # testbed_micropython
    testbed_instance: str = ""
    # ch_hans_1
    time_start: str = ""
    # 2025-04-18 23:22:12
    time_end: str = ""
    # 2025-04-18 23:43:14
    ref_firmware: str = ""
    # "https://github.com/micropython/micropython.git@master",
    ref_firmware_metadata: GitMetadata | None = None
    # "git describe --dirty"
    ref_tests: str = ""
    # "https://github.com/dpgeorge/micropython@master",
    ref_tests_metadata: GitMetadata | None = None
    # "git describe --dirty"
    trigger: str = ""
    # "https://github.com/micropython/micropython/pull/17091"
    commandline: str = ""
    # mptest.cli test --only-test=RUN-TESTS_EXTMOD_HARDWARE --no-multiprocessing --flash-skip
    log_output: str = ""
    # logger_20_info.log
    log_directory: str = ""
    error: str = "Test never finished..."
    directories: dict[str, str] = dataclasses.field(default_factory=dict)
    # {"F": "/home/xy/firmware/microython", "R", "/home/xy/results"}
    git_ref: dict[str, str] = dataclasses.field(default_factory=dict)
    # {"F": "https://github.com/micropython/micropython.git@master"}
    xfailed: str = ""
    """
    'mptest test --xfailed': the xfailed file, example: 'xfailed_master_478.json'.
    Empty: no xfailed file.
    Missing in 'context.json' created before 'xfailed' was introduced.
    """

    def __post_init__(self) -> None:
        pass

    @property
    def xfailed_file(self) -> str | None:
        """
        The parameter 'xfailed_file' for the reports, see util_xfailed.filename_xfailed().
        """
        return self.xfailed or None

    def set_directory(self, tag: DirectoryTag, directory: str | pathlib.Path) -> None:
        if isinstance(directory, pathlib.Path):
            directory = str(directory)
        assert isinstance(tag, DirectoryTag)
        assert isinstance(directory, str)
        self.directories[tag.name] = directory

    def set_git_ref(self, tag: DirectoryTag, git_ref: str) -> None:
        assert isinstance(tag, DirectoryTag)
        assert isinstance(git_ref, str)
        self.git_ref[tag.name] = git_ref

    @staticmethod
    def from_dict(json_dict: dict[typing.Any, typing.Any]) -> ResultContext:
        for key in ("ref_firmware_metadata", "ref_tests_metadata"):
            if json_dict[key] is None:
                continue
            # Ignore keys unknown to the installed version of 'git_cached_repo'
            field_names = {f.name for f in dataclasses.fields(GitMetadata)}
            metadata_dict = {
                k: v for k, v in json_dict[key].items() if k in field_names
            }
            for key_command in ("command_describe", "command_log"):
                metadata_dict[key_command] = MetadataGitCommand(
                    **metadata_dict[key_command]
                )
            json_dict[key] = GitMetadata(**metadata_dict)

        result_context = ResultContext(**json_dict)
        return result_context

    @staticmethod
    def factory(filename: pathlib.Path) -> ResultContext:
        assert isinstance(filename, pathlib.Path)

        json_text = filename.read_text()
        json_dict = json.loads(json_text)
        return ResultContext.from_dict(json_dict=json_dict)

    @staticmethod
    def read_xfailed_file(*, directory_results: pathlib.Path) -> str | None:
        """
        The xfailed file of a testrun, see 'xfailed'.
        """
        result_context = ResultContext.factory(
            directory_results / util_constants.FILENAME_CONTEXT_JSON
        )
        return result_context.xfailed_file

    @property
    def pr_marker(self) -> str:

        def get_sha() -> str:
            v = self.ref_tests_metadata
            if v is None:
                return ""
            return v.commit_hash

        h = util_github.JsonCommitHash.factory_parameters(
            sha=get_sha(),
            status="ok",
            datetime=self.time_start,
        )
        return h.text

    @property
    def pr_link(self) -> str | None:
        ref = self.ref_firmware2
        if ref.pr is None:
            return None
        return ref.url_link

    @property
    def ref_firmware2(self) -> GitRef:
        return GitRef.factory(self.ref_firmware)

    @property
    def ref_tests2(self) -> GitRef:
        return GitRef.factory(self.ref_tests)

    def url_tests_file(self, *, file: str) -> str | None:
        """
        The link to a file in the micropython tests repository.
        file: Example: tests/run-tests.py
        Example return:
          https://github.com/micropython/micropython/tree/master/tests/run-tests.py
          For a PR, the head branch:
          https://github.com/hmaerki/fork_micropython/tree/alif-txidle-test-timing/tests/run-tests.py
          For a PR, if the head branch is not known:
          https://github.com/micropython/micropython/tree/f658fad39ed318b33f28353f6af1541996af007a/tests/run-tests.py
        Return None: The tests repository is not known.
        """
        if self.ref_tests_metadata is not None:
            return self.ref_tests_metadata.url_file(file=file)
        ref_tests = self.git_ref.get(DirectoryTag.T, None)
        if ref_tests is None:
            return None
        ref = GitRef.factory(ref=ref_tests)
        return ref.link(file=file)

    def url_test(self, *, python_test: str) -> str | None:
        """
        The link to a test in the micropython tests repository.
        python_test: Example: basics/builtin_pow3_intbig.py
          python_test="": The url of the tests directory.
        Example return: https://github.com/micropython/micropython/tree/master/tests/basics/builtin_pow3_intbig.py
        Return None: The tests repository is not known.
        """
        return self.url_tests_file(file=f"{MICROPYTHON_DIRECTORY_TESTS}/{python_test}")

    @property
    def time_start_datetime(self) -> datetime:
        time_str = util_constants.patch_time_format(self.time_start)
        return datetime.strptime(time_str, util_constants.TIME_FORMAT)

    @property
    def time_end_datetime(self) -> datetime:
        time_str = util_constants.patch_time_format(self.time_end)
        return datetime.strptime(time_str, util_constants.TIME_FORMAT)

    @property
    def time_start_text(self) -> str:
        return datetime.strftime(
            self.time_start_datetime, util_constants.FORMAT_HTTP_STARTED_AT
        )

    @property
    def time_duration_text(self) -> str:
        duration = self.time_end_datetime - self.time_start_datetime
        return util_constants.seconds_to_duration(seconds=int(duration.total_seconds()))

    @property
    def time_duration_s(self) -> float:
        duration = self.time_end_datetime - self.time_start_datetime
        return duration.total_seconds()

    @property
    def worflow_job_number(self) -> str:
        log_directory = self.log_directory
        # Example log_directory:
        #  https://reports.octoprobe.org/github_selfhosted_testrun_483/
        #  /home/maerki/work_octoprobe/testbed_micropython/testresults/
        github_workflow = (
            f"/{util_constants.GITHUB_PREFIX}{util_constants.GITHUB_WORKFLOW}_"
        )

        pos = log_directory.find(github_workflow)
        if pos == -1:
            return ""
        job_number = log_directory[pos + len(github_workflow) :]
        return job_number.rstrip("/")


@dataclasses.dataclass(slots=True)
class ResultTestGroup:
    """
    This corresponds to 'context_testgroup.json'.
    It consists of:
    * The metadata of a test results directory.
    * The outcome of all tests
    """

    directory_relative: str = ""
    testgroup: str = ""
    """
    Example: RUN-TESTS_EXTMOD_HARDWARE
    """
    testid: str = ""
    """
    Example: RUN-TESTS_EXTMOD_HARDWARE#b@5f2c-RPI_PICO2-RISCV-second
    Unique id of a testrun
    """
    tentacle_variant: str = ""
    """
    Example: 5f2c-RPI_PICO2-RISCV
    Used to group by tentacles.
    """
    tentacle_variant_role: str = ""
    """
    Example: 5f2c-RPI_PICO2-RISCV-first
    Used to group by tentacles.
    """
    commandline: str = ""
    """
    Example: RUN-TESTS_STANDARD
    """
    # tentacle_role: str = ""
    # """
    # Example: second
    # """
    tentacle_mcu: str = ""
    """
    Example: rp2,esp32
    """
    tentacle_reference: str = ""
    """
    Example: 5f2c-RPI_PICO_W
    This is the tentacle which is used as a reference.
    For example '6038-RPI_PICO_W' in 'RUN-MULTITESTS_MULTIBLUETOOTH' or 'RUN-MULTITESTS_MULTINET'.
    This pico is used the test bluetooth against.
    """
    time_start: str = ""
    """
    Example: 2025-04-18 23:22:12
    """
    time_end: str = ""
    """
    Example: 2025-04-18 23:43:14
    """
    log_output: str = ""
    """
    Example: logger_20_info.log
    """
    outcomes: list[ResultTestOutcome] = dataclasses.field(default_factory=list)
    msg_error: str = "Test never finished..."
    """
    Error message.
    "": No error
    """
    msg_skipped: str = ""
    """
    Example:
    It looks like the firmware has not been compiled, but the test requires '--via-mpy'!
    """

    def __post_init__(self) -> None:
        pass

    @property
    def is_error(self) -> bool:
        return self.msg_error != ""

    @property
    def is_skip(self) -> bool:
        return self.msg_skipped != ""

    @property
    def test_outcomes(self) -> dict[str, Outcome]:
        """
        test name -> outcome of this testrun.
        A testgroup without outcomes provides one test without name: 'error' or 'skipped'.
        Example: {'basics/int_big.py': 'passed', 'basics/0prelim.py': 'xfailed'}
        """
        if len(self.outcomes) > 0:
            return {o.name: Outcome(o.outcome) for o in self.outcomes}
        if self.is_error:
            return {"": Outcome.RUN_ERROR}
        if self.is_skip:
            return {"": Outcome.SKIPPED}
        return {}

    @property
    def outcome_icons(self) -> typing.Iterator[tuple[tuple[str, str], Outcome]]:
        """
        ((testid, test name), icon) for every test of this testrun.
        The key is the same for all testruns of a test: See 'AggregateOutcome.factory_merged()'.
        """
        for name, outcome in self.test_outcomes.items():
            yield (self.testid, name), outcome

    @property
    def results_failed(self) -> list[ResultTestOutcome]:
        return self._result_count(Outcome.FAILED)

    @property
    def results_skipped(self) -> list[ResultTestOutcome]:
        return self._result_count(Outcome.SKIPPED)

    @property
    def results_success(self) -> list[ResultTestOutcome]:
        return self._result_count(Outcome.PASSED)

    @property
    def board_variant(self) -> str:
        """
        Example tentacle_variant: 5f2c-RPI_PICO2-RISCV
        Return  "RPI_PICO2-RISCV"
        """
        _serial, _, board_variant = self.tentacle_variant.partition(
            DELIMITER_SERIAL_BOARD
        )
        return board_variant

    # @property
    # def tentacle_role(self) -> str:
    #     1 / 0
    #     return self._result_count(Outcome.PASSED)

    def _result_count(self, outcome: Outcome) -> list[ResultTestOutcome]:
        test_results = [r for r in self.outcomes if r.outcome == outcome]
        return sorted(test_results, key=lambda r: r.name)

    @property
    def testrun_spec(self) -> TestRunSpec | None:
        """
        Find the testgroup 'RUN-TESTS_EXTMOD_HARDWARE'
        """
        from ..mptest.util_testrunner import DICT_TESTRUN_SPECS

        return DICT_TESTRUN_SPECS.get_testrunspec(label=self.testgroup, mandatory=False)

    @property
    def required_fut(self) -> str:
        """
        Example: FUT_MCU_ONLY
        Empty if the testgroup is unknown.
        """
        testrun_spec = self.testrun_spec
        if testrun_spec is None:
            return ""
        return testrun_spec.required_fut.name

    @property
    def required_fut_order(self) -> int:
        """
        The order of the FUT as defined in EnumFut.
        Unknown FUTs are sorted last.
        """
        from ..constants import EnumFut

        names = [fut.name for fut in EnumFut]
        try:
            return names.index(self.required_fut)
        except ValueError:
            return len(names)

    def testgroup_html(
        self,
        result_context: ResultContext,
    ) -> tags.a | str:
        """
        Example return:
          <a href="https://github.com/micropython/micropython/tree/master/tests/run-tests.py" title="RUN-TESTS_EXTMOD_HARDWARE">run-tests.py --test-dirs=extmod_hardware</a>
        """
        assert isinstance(result_context, ResultContext)

        # Find the testgroup 'RUN-TESTS_EXTMOD_HARDWARE'
        testspec = self.testrun_spec
        if testspec is None:
            return self.testgroup

        label_intuitive = testspec.label_intuitive

        url_testgroup = self.url_testgroup(result_context=result_context)
        if url_testgroup is None:
            return f"{label_intuitive} ({self.testgroup})"

        return link(
            label=label_intuitive,
            href=url_testgroup,
            title=self.testgroup,
        )

    def url_testgroup(self, *, result_context: ResultContext) -> str | None:
        """
        The link to the executable of the testrunspec in the micropython tests repository.
        Example return: https://github.com/micropython/micropython/pull/19824/tests/run-natmodtests.py
        Return None: The testrunspec or the tests repository is not known.
        """
        testspec = self.testrun_spec
        if testspec is None:
            return None

        return result_context.url_tests_file(
            file=MICROPYTHON_DIRECTORY_TESTS + "/" + testspec.command_executable
        )

    @property
    def label_order(self) -> str:
        """
        Example: e_extmod/RUN-TESTS_EXTMOD_HARDWARE
        fallback: RUN-TESTS_EXTMOD_HARDWARE
        """
        testrun_spec = self.testrun_spec
        if testrun_spec:
            return testrun_spec.label_order + "/" + self.testgroup
        return self.testgroup

    def test_filename_link(
        self,
        result_context: ResultContext,
        python_test: str,
    ) -> tags.a | str:
        """
        Example return:
          <a href="https://github.com/micropython/micropython/tree/master/tests/basics/builtin_pow3_intbig.py">basics/builtin_pow3_intbig.py</a>
        """
        assert isinstance(result_context, ResultContext)

        url_test = result_context.url_test(python_test=python_test)
        if url_test is None:
            return python_test

        return link(
            label=python_test,
            href=url_test,
        )
