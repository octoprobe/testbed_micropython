from __future__ import annotations

import dataclasses
import itertools
import logging
import pathlib
import urllib.parse

import dominate
from dominate import tags
from dominate.util import raw, text
from git_cached_repo.git_cached_repo import GitMetadata
from octoprobe.util_constants import DirectoryTag
from octoprobe.util_pytest import util_logging

from testbed_micropython.constants import EnumFut
from testbed_micropython.report_test import util_constants, util_dominate_table
from testbed_micropython.report_test.util_baseclasses import (
    GitRef,
    Outcome,
    ResultTestGroup,
)
from testbed_micropython.report_test.util_html import (
    HTML_SCRIPT_OPEN_DETAILS,
    HTML_STYLE,
    link,
)
from testbed_micropython.report_test.util_testreport import Data
from testbed_micropython.report_test.util_testreport_by_test import (
    Group,
    count_failed,
    icon_test_outcome,
)
from testbed_micropython.report_test.util_testreport_pr import PrTable
from testbed_micropython.report_test.util_testreport_summary import DataSummaryLine

logger = logging.getLogger(__name__)


def _hidezero(i: int) -> str:
    return "" if i == 0 else str(i)


@dataclasses.dataclass(frozen=True, slots=True)
class SummaryColumn:
    """
    A column in the table 'Summary'.
    """

    line1: str
    """
    Header row 1. Example: 'Groups'
    Neighbouring columns with the same 'line1' are merged (colspan).
    """
    line2: str
    """
    Header row 2. Example: 'run'
    """
    member_name: str
    """
    The attribute of 'DataSummaryLine'. Example: 'group_run'
    """


_COLUMNS_GROUPS: list[SummaryColumn] = [
    SummaryColumn(line1="Groups", line2="run", member_name="group_run"),
    SummaryColumn(line1="Groups", line2="skipped", member_name="group_skipped"),
    SummaryColumn(line1="Groups", line2="retried", member_name="group_error"),
]
_COLUMNS_TESTS: list[SummaryColumn] = [
    SummaryColumn(line1="Tests", line2="passed", member_name="tests_passed"),
    SummaryColumn(line1="Tests", line2="skipped", member_name="tests_skipped"),
    SummaryColumn(line1="Tests", line2="xfailed", member_name="tests_xfailed"),
]
_COLUMN_TESTS_FAILED = SummaryColumn(
    line1="Tests", line2="failed", member_name="tests_failed"
)
"""
Always appended as last column. Rendered as a link to the failures.
"""


def _li(*children: tags.html_tag | str) -> tags.li:
    """
    A list item with its content in a paragraph.
    """
    return tags.li(tags.p(*children))


class ReportRenderer:
    def __init__(
        self,
        directory_results: pathlib.Path,
        label: str,
        url_reports: str,
        xfail_file: str | None,
    ) -> None:
        """
        xfail_file: The xfail file which changes 'failed' to 'xfailed'.
          See util_xfail.filename_xfail().
        """
        assert isinstance(directory_results, pathlib.Path)
        assert isinstance(label, str)
        assert isinstance(url_reports, str)
        assert isinstance(xfail_file, str | None)

        self.directory_results = directory_results
        self.label = label
        self.url_reports = url_reports
        self.data = Data.gather_json_files(
            directory_results=directory_results,
            xfail_file=xfail_file,
        )
        self.list_directory_expansion: list[tuple[str, str]] = []
        self._init()

    def _init(self) -> None:
        assert not self.url_reports.endswith("/")
        # Example self.url_reports: https://reports.octoprobe.org
        dict_expansions: dict[str, str] = {
            DirectoryTag.R: f"{self.url_reports}/{self.label}/",
            DirectoryTag.P: "",
        }
        for tag, directory in self.data.result_context.directories.items():
            if not directory.endswith("/"):
                directory += "/"
            expansion = dict_expansions.get(tag, None)
            if expansion is None:
                continue
            self.list_directory_expansion.append((directory, expansion))
        # Take the longest path first
        self.list_directory_expansion.sort(key=lambda e: len(e[0]), reverse=True)

    def write_xfail_template(self) -> None:
        filename_xfail = self.directory_results / "octoprobe_xfail_template.json"
        r = self.data.get_xfail_list()
        r.write(filename=filename_xfail)

    def render(self, action_url: str | None = None) -> None:
        assert isinstance(action_url, str | None)

        def purge() -> None:
            """
            Remove the reports of a previous run: All files starting with one of the stems.
            Example: octoprobe_detail_report.html, octoprobe_detail_report_include.html, octoprobe_detail_report.json.gz
            """
            filename_stems = (
                "octoprobe_pr_compact",
                util_constants.FILENAME_OCTOPROBE_SUMMARY_REPORT_STEM,
                util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM,
                util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM,
            )
            for filename in self.directory_results.iterdir():
                if filename.is_file() and filename.name.startswith(filename_stems):
                    filename.unlink()

        purge()

        def write(filename_stem: str, doc: dominate.document) -> None:
            filename_html = self.directory_results / f"{filename_stem}.html"
            filename_html.write_text(doc.render(), encoding="utf-8")

        if util_constants.SKIP_OCTOPROBE_SUMMARY_REPORT:
            write(
                filename_stem=util_constants.FILENAME_OCTOPROBE_SUMMARY_REPORT_STEM,
                doc=self._render_summary_report(
                    title="Octoprobe summary report",
                    action_url=action_url,
                ),
            )
        write(
            filename_stem=util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM,
            doc=self._render_pr_report(title="Octoprobe PR report"),
        )

        from testbed_micropython.report_test import util_html_prettify

        # Create the PR-Issue version of the PR report by removing all styles.
        util_html_prettify.prettify(
            filename_html=self.directory_results
            / f"{util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM}.html",
            remove_styles=True,
            suffix=".shtm",
        )

        filename_header = (
            self.directory_results
            / util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE
        )
        filename_header.write_text(
            self._render_detail_report_include(action_url=action_url).render(),
            encoding="utf-8",
        )

    def _render_detail_report_include(self, action_url: str | None) -> tags.div:
        """
        A html fragment: The header of the summary report.
        See: util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE
        """
        fragment = tags.div(cls="octoprobe-detail-report-include")
        with fragment:
            # 'cls="section"': styled by 'octoprobe_detail_report.html'.
            with tags.details(id="links", cls="section"):
                tags.summary("Links")
                with tags.ul():
                    self._render_links(action_url=action_url)
            with tags.details(id="summary", cls="section"):
                tags.summary("Summary")
                self._render_summary(
                    columns=_COLUMNS_GROUPS + _COLUMNS_TESTS,
                    link_detail_filter=True,
                )
            with tags.details(id="pr_report", cls="section"):
                tags.summary("PR Report")
                self._render_pr_report_section()
            with tags.details(id="testrun", cls="section"):
                tags.summary("Testrun")
                with tags.ul():
                    self._render_testrun()
            with tags.details(id="git_repo", cls="section"):
                tags.summary("Git repo")
                with tags.ul():
                    self._render_git_repo()
            # On the same level as the sections above.
            self._render_testgroups_error()
        return fragment

    def _fix_links(self, report_text: str) -> str:
        for directory, expansion in self.list_directory_expansion:
            report_text = report_text.replace(directory, expansion)
        return report_text

    def _link_fixed(self, href: str, label: str | None = None) -> tags.a:
        href = self._fix_links(href)
        return link(label=href if label is None else label, href=href)

    @staticmethod
    def _new_document(title: str) -> dominate.document:
        doc = dominate.document(title=title)
        doc["lang"] = "en"
        doc.head.children.insert(0, tags.meta(charset="utf-8"))
        with doc.head:
            tags.style(HTML_STYLE)
        return doc

    def _render_summary_report(
        self,
        title: str,
        action_url: str | None,
    ) -> dominate.document:
        doc = self._new_document(title=title)
        with doc.head:
            # Not in the PR report: Github strips <script>.
            tags.script(raw(HTML_SCRIPT_OPEN_DETAILS))
        with doc:
            tags.h1(title)
            self._render_header(action_url=action_url)
            tags.h2("Summary")
            self._render_summary(
                columns=_COLUMNS_GROUPS + _COLUMNS_TESTS,
                link_detail_filter=False,
            )
            tags.h2("Failures")
            self._render_failures(only_failures=True)
            self._render_testgroups_error()
            self._render_testgroups(
                title="Testsgroups which where skipped",
                column_msg="Skip Reason",
                icon=None,
                testgroups=[
                    (g, g.msg_skipped) for g in self.data.testgroups_success_ordered
                ],
            )
        return doc

    def _render_pr_report(self, title: str) -> dominate.document:
        """
        A short report, compact enough to be posted as a comment on a PR.
        """
        data = self.data
        rc = data.result_context
        url_details_report = (
            rc.log_directory.rstrip("/")
            + f"/{util_constants.FILENAME_OCTOPROBE_DETAIL_REPORT_STEM}.html"
        )

        doc = self._new_document(title=title)
        with doc:
            raw(rc.pr_marker)
            tags.h2(title)
            with tags.ul():
                tags.li(
                    link(
                        label="How to use this report",
                        href=util_constants.URL_DOCS_PR_REPORT,
                    )
                )
                tags.li(
                    f"Duration: {rc.time_duration_text}, {data.tests_total} tests run, {data.duration_per_test_text}"
                )
                ports = ", ".join(data.ports)
                tags.li(f"Tested ports: {ports}")
                with tags.li():
                    self._link_fixed(
                        url_details_report,
                        label=f"Detail Report {rc.worflow_job_number}".strip(),
                    )
                    text(", ")
                    self._link_fixed(rc.log_directory, label="Logdirectory")
                if rc.error:
                    tags.li(tags.strong(f"Error: {rc.error}"))
            self._render_pr_table(
                pr_table=PrTable.factory(testgroups=data.testgroups),
                url_details_report=self._fix_links(url_details_report),
            )
        return doc

    def _render_pr_report_section(self) -> None:
        """
        The section 'PR Report' in 'octoprobe_detail_report.html'.
        Only what is not already in the other sections.
        """
        data = self.data
        self._render_pr_table(
            pr_table=PrTable.factory(testgroups=data.testgroups),
            url_details_report=None,
        )

    def _render_pr_table(
        self,
        *,
        pr_table: PrTable,
        url_details_report: str | None,
    ) -> None:
        """
        url_details_report: None if rendered in the detail report itself:
          The links then filter this page.

        Rows: mcu and tentacle
        Columns: FUT
        Cell: The icon over all runs of all testgroups of this FUT,
          linked to the detail report, filtered by FUT, mcu, tentacle and outcome.
          The outcome is the one of the icon: The detail report merges and aggregates the same way.
          Example: .../octoprobe_detail_report.html?fut=FUT_MCU_ONLY&mcu=esp32&tentacle=0c30-ESP32_C3_DEVKIT&outcome=failed
        """
        tentacles = pr_table.tentacles
        futs = pr_table.futs

        with tags.table():
            with tags.thead():
                with tags.tr():
                    tags.th("MCU", rowspan=2)
                    tags.th("Board", rowspan=2)
                    tags.th("FUT", colspan=len(futs), title="Feature Under Test")
                with tags.tr():
                    for fut in futs:
                        tags.th(fut.text, title=fut.fut)

            mcu_spans = util_dominate_table.spans(
                items=tentacles, key=lambda tentacle: tentacle.mcu
            )
            with tags.tbody():
                for tentacle, mcu_span in zip(tentacles, mcu_spans, strict=True):
                    with tags.tr():
                        if mcu_span > 0:
                            tags.td(
                                tentacle.mcu,
                                cls="left",
                                **util_dominate_table.rowspan(mcu_span),
                            )
                        tags.td(
                            tentacle.board_variant,
                            cls="left",
                            title=tentacle.tentacle_variant,
                        )
                        for fut in futs:
                            cell = fut.cells.get(tentacle)
                            if cell is None:
                                # This FUT was not tested on this tentacle
                                tags.td()
                                continue
                            icon = cell.icon
                            log_output = cell.log_output
                            if log_output is None:
                                tags.td(tags.span(icon.icon, title=cell.text))
                                continue
                            # The parameters: see 'FILTER_CATEGORIES' in octoprobe_detail_report.html
                            params = urllib.parse.urlencode(
                                {
                                    "fut": fut.fut,
                                    "mcu": tentacle.mcu,
                                    "tentacle": tentacle.tentacle_variant,
                                    "outcome": icon.term,
                                }
                            )
                            if url_details_report is None:
                                tags.td(
                                    tags.a(
                                        icon.icon,
                                        href=f"?{params}",
                                        title=cell.text,
                                        cls="icon-link",
                                    )
                                )
                                continue
                            tags.td(
                                link(
                                    label=icon.icon,
                                    href=f"{url_details_report}?{params}",
                                    title=cell.text,
                                    cls="icon-link",
                                )
                            )

    def _render_header(self, action_url: str | None) -> None:
        with tags.ul():
            self._render_links(action_url=action_url)
            self._render_testrun()
            self._render_git_repo()

    def _render_links(self, action_url: str | None) -> None:
        children: list[tags.html_tag | str] = [
            link(
                label="PR Report",
                href=f"./{util_constants.FILENAME_OCTOPROBE_PR_REPORT_STEM}.html",
            ),
            ", ",
            link(label="Logdirectory", href="."),
            ", ",
            link(label="Logoutput", href=f"./{util_logging.LOGFILENAME_HACK}"),
        ]
        if action_url:
            children += [", ", link(label="Github Action", href=action_url)]
        _li(*children)

    def _render_testrun(self) -> None:
        data = self.data
        rc = data.result_context
        if rc.error:
            _li(tags.strong(f"Error: {rc.error}"))
        _li(f"Trigger: {rc.trigger}")
        _li(f"Testbed: {rc.testbed_instance} {rc.testbed_name}")
        _li(f"Start - End: {rc.time_start} - {rc.time_end}")
        _li(f"Duration: {rc.time_duration_text} {data.duration_per_test_text}")
        if data.xfail_file:
            _li(f"XFail: {data.xfail_file.filename.name}")
        # The tentacles used as a reference, for example in multitests.
        # Example: ['5f2c-RPI_PICO_W']
        references = sorted({g.tentacle_reference for g in data.testgroups} - {""})
        if len(references) > 0:
            _li(f"Reference: {', '.join(references)}")

    def _render_git_repo(self) -> None:
        rc = self.data.result_context
        if rc.pr_link:
            _li("PR: ", self._link_fixed(rc.pr_link))
        self._render_repo(
            label="Repo Firmware",
            ref=rc.ref_firmware2,
            metadata=rc.ref_firmware_metadata,
        )
        self._render_repo(
            label="Repo Tests",
            ref=rc.ref_tests2,
            metadata=rc.ref_tests_metadata,
        )

    def _render_repo(
        self,
        label: str,
        ref: GitRef,
        metadata: GitMetadata | None,
    ) -> None:
        with tags.li():
            with tags.p(f"{label}: ", ref.html):
                if metadata is None:
                    return
                text(" ")
                link(label=metadata.commit_comment, href=metadata.url_commit_hash)
                url_head_branch = metadata.url_head_branch
                head_label = metadata.head_label
                if url_head_branch is not None and head_label is not None:
                    text(" ")
                    link(label=head_label, href=url_head_branch)
            with tags.details():
                tags.summary("git log")
                tags.pre(metadata.command_log.stdout)

    def _render_summary(
        self,
        *,
        columns: list[SummaryColumn],
        link_detail_filter: bool,
    ) -> None:
        """
        link_detail_filter:
          True: 'Tests failed' links to 'octoprobe_detail_report.html' with
            the filter preset by url parameters: see 'applyUrlParams()'.
          False: 'Tests failed' links to the anchor in the summary report.
        """
        rc = self.data.result_context

        def label(line: DataSummaryLine) -> tags.a | str:
            if line.testgroup is None:
                return line.label
            return line.testgroup.testgroup_html(result_context=rc)

        def fut(line: DataSummaryLine) -> str:
            """
            Example: 'Testing the mcu only (FUT_MCU_ONLY)'
            """
            if line.testgroup is None:
                return ""
            required_fut = line.testgroup.required_fut
            try:
                comment = EnumFut.factory(required_fut).comment
            except KeyError:
                return required_fut
            return f"{comment} ({required_fut})"

        def tests_failed(line: DataSummaryLine) -> tags.html_tag | str:
            if line.tests_failed == 0:
                return ""
            if link_detail_filter:
                # 'tests_failed' counts failed runs: A test with a failed
                # run has the outcome 'failed' or 'flaky'.
                params = {"outcome": "failed,flaky"}
                if line.group_label:
                    params = {"testgroup": line.group_label, **params}
                href = "?" + urllib.parse.urlencode(params, safe=",")
                return tags.strong(tags.a(line.tests_failed, href=href))
            if line.group_label:
                href = "#" + util_constants.anchor_testrunspec(label=line.group_label)
                return tags.strong(tags.a(line.tests_failed, href=href))
            return tags.strong(line.tests_failed)

        with tags.table():
            # 'Tests failed' is always the last column.
            header_columns = [*columns, _COLUMN_TESTS_FAILED]
            with tags.thead():
                # Header row 1: 'FUT', 'Test', 'Icon' and the column groups
                with tags.tr():
                    tags.th("FUT", rowspan=2)
                    tags.th("Testrunspec", rowspan=2)
                    tags.th("Outcome", rowspan=2)
                    for column, colspan in util_dominate_table.iter_colums(
                        columns=header_columns, key=lambda c: c.line1
                    ):
                        tags.th(column.line1, colspan=colspan)
                # Header row 2: the columns
                with tags.tr():
                    for column in header_columns:
                        tags.th(column.line2)
            lines = self.data.summary
            # Merge equal FUTs. The 'Total' line (FUT None) is never merged.
            fut_spans = util_dominate_table.spans(
                items=lines, key=lambda line: fut(line) or None
            )
            with tags.tbody():
                for line, fut_span in zip(lines, fut_spans, strict=True):
                    with tags.tr():
                        if fut_span > 0:
                            tags.td(
                                fut(line),
                                cls="left",
                                **util_dominate_table.rowspan(fut_span),
                            )
                        tags.td(label(line), cls="left")
                        tags.td(line.icon.html)
                        for column in columns:
                            tags.td(_hidezero(getattr(line, column.member_name)))
                        tags.td(tests_failed(line))

    def _render_failures(self, only_failures: bool) -> None:
        data = self.data

        groups = data.summary_by_test(only_failures=only_failures)
        # 'groups' is sorted by FUT
        groups_by_fut = itertools.groupby(
            groups, key=lambda group: group.testgroup.required_fut
        )
        for fut, groups_fut_iter in groups_by_fut:
            groups_fut = list(groups_fut_iter)
            outcomes_fut = [o for group in groups_fut for o in group.outcomes]
            with tags.details(id=util_constants.anchor_fut(fut=fut)):
                with tags.summary():
                    tags.strong(
                        icon_test_outcome(outcomes=outcomes_fut).html,
                        f" FUT: {fut or 'unknown'}",
                        _text_failed(count=count_failed(outcomes=outcomes_fut)),
                    )
                # <dd> is indented by default: No CSS required (Github strips CSS).
                with tags.dl(), tags.dd():
                    for group in groups_fut:
                        self._render_failures_group(group=group)

    def _render_failures_group(self, *, group: Group) -> None:
        data = self.data
        rc = data.result_context

        with tags.details(id=group.group_anchor):
            with tags.summary():
                tags.strong(
                    group.icon.html,
                    " Testrunspec: ",
                    group.testgroup.testgroup_html(result_context=rc),
                    _text_failed(count=count_failed(outcomes=group.outcomes)),
                )
            self._render_failures_group_table(group=group)

    def _render_failures_group_table(self, *, group: Group) -> None:
        data = self.data
        rc = data.result_context

        if group.tentacle_reference:
            tags.p(f"Reference: {group.tentacle_reference}")

        with tags.table():
            with tags.thead():
                # Header row 1: mcu
                with tags.tr():
                    tags.th("Test", rowspan=2)
                    columns = group.outcome_columns_sorted
                    for outcome_column, colspan in util_dominate_table.iter_colums(
                        columns=columns, key=lambda c: c.mcu
                    ):
                        tags.th(outcome_column.mcu, colspan=colspan)
                # Header row 2: tentacle
                with tags.tr():
                    for outcome_column in group.outcome_columns_sorted:
                        with tags.th():
                            for i, header_line in enumerate(
                                outcome_column.header_lines
                            ):
                                if i > 0:
                                    tags.br()
                                text(header_line)
            with tags.tbody():
                for outcomes_for_one_test in group:
                    with tags.tr():
                        tags.td(
                            outcomes_for_one_test.icon.html,
                            " ",
                            outcomes_for_one_test.test_name_link(rc),
                            cls="left",
                        )
                        for outcome_column in group.outcome_columns_sorted:
                            outcomes_for_one_test.outcome_cell(
                                outcome_column=outcome_column,
                                fix_links=self._fix_links,
                                xfail_file=data.xfail_file,
                            )

    def _render_testgroups_error(self) -> None:
        self._render_testgroups(
            title="Testgroup errors - ignored and retried",
            details_id="testgroup_errors",
            column_msg="Error",
            icon=Outcome.RUN_ERROR,
            testgroups=[(g, g.msg_error) for g in self.data.testgroups_error_ordered],
        )

    def _render_testgroups(
        self,
        *,
        title: str,
        column_msg: str,
        icon: Outcome | None,
        testgroups: list[tuple[ResultTestGroup, str]],
        details_id: str | None = None,
    ) -> None:
        """
        icon: If not None, every line starts with this icon.
        details_id: If not None, the id of the <details>: a section of 'octoprobe_detail_report.html'.
        """
        rc = self.data.result_context

        rows = [(testgroup, msg) for testgroup, msg in testgroups if msg]

        attrs = {} if details_id is None else {"id": details_id, "cls": "section"}
        with tags.details(**attrs):
            tags.summary(title)
            with tags.table():
                with tags.thead(), tags.tr():
                    tags.th("Testgroup")
                    tags.th("Logfile")
                    tags.th(column_msg)
                if not rows:
                    return
                with tags.tbody():
                    for testgroup, msg in rows:
                        with tags.tr():
                            tags.td(
                                *([icon.html, " "] if icon is not None else []),
                                testgroup.testgroup_html(result_context=rc),
                                tags.br(),
                                testgroup.tentacle_variant,
                                cls="left",
                            )
                            tags.td(
                                self._link_fixed(testgroup.log_output, label="logfile")
                            )
                            tags.td(tags.pre(tags.code(self._fix_links(msg))))


def _text_failed(*, count: int) -> str:
    """
    Example: ' - 6 failed'
    """
    if count == 0:
        return ""
    return f" - {count} failed"
