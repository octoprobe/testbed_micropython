from __future__ import annotations

import dataclasses
import enum

from dominate import tags


class IconTopic(enum.StrEnum):
    TEST_OUTCOME = "Test outcome"
    TEST_RUN = "Test run"


@dataclasses.dataclass(frozen=True, slots=True)
class _OutcomeIconSpec:
    topic: IconTopic
    term: str
    icon: str
    comment: str
    severity: int


class EnumOutcomeIcon(enum.Enum):
    """
    The terms and icons used in the reports.
    See: testbed_micropython_reports/experiments/report_formats/AGENT_report_design.md
    """

    PASSED = _OutcomeIconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="passed",
        icon="✅",
        comment="One or more tests passed.",
        severity=0,
    )
    FLAKY = _OutcomeIconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="flaky",
        icon="〜",
        comment="Some tests passed, others failed.",
        severity=1,
    )
    SKIPPED = _OutcomeIconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="skipped",
        icon="↷",
        comment="All tests failed.",
        severity=2,
    )
    FAILED = _OutcomeIconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="failed",
        icon="❌",
        comment="All tests failed.",
        severity=3,
    )
    RUN_SUCCESS = _OutcomeIconSpec(
        topic=IconTopic.TEST_RUN,
        term="success",
        icon="🔵",
        comment="The test could be executed successfuly. The test outcome is valid.",
        severity=0,
    )
    RUN_ERROR = _OutcomeIconSpec(
        topic=IconTopic.TEST_RUN,
        term="error",
        icon="🔴",
        comment="Test test could not be executed. For example the flashing failed. There is NO test outcome.",
        severity=4,
    )

    @property
    def topic(self) -> IconTopic:
        return self.value.topic

    @property
    def term(self) -> str:
        """
        Example: 'passed', 'flaky'
        Not called 'name' as this would shadow 'Enum.name'.
        """
        return self.value.term

    @property
    def comment(self) -> str:
        return self.value.comment

    @property
    def icon(self) -> str:
        return self.value.icon

    @property
    def severity(self) -> int:
        return self.value.severity

    @property
    def html(self) -> tags.span:
        """
        The icon with a title (tooltip).
        """
        return tags.span(self.icon, title=f"{self.term}: {self.comment}")

    @staticmethod
    def factory_test_outcome(*, passed: bool, failed: bool) -> EnumOutcomeIcon:
        """
        passed: At least one test passed (or xfailed).
        failed: At least one test failed.
        """
        if failed:
            return EnumOutcomeIcon.FLAKY if passed else EnumOutcomeIcon.FAILED
        if passed:
            return EnumOutcomeIcon.PASSED
        return EnumOutcomeIcon.SKIPPED


class MergedOutcomeIcon:
    """
    See: https://www.octoprobe.org/testbed_micropython/design/50_reports.html#outcomes

    If there are multiple testruns for one test, this rule applies.

    If all outcomes equal, this becomes merged outcome.
    else: flaky.
    """

    def __init__(self, list_outcomes: list[EnumOutcomeIcon] | None = None) -> None:
        self.outcome: EnumOutcomeIcon | None = None
        if list_outcomes is not None:
            for outcome in list_outcomes:
                self.push(outcome)

    def push(self, outcome: EnumOutcomeIcon) -> None:
        if self.outcome is None:
            self.outcome = outcome
            return
        if self.outcome != outcome:
            self.outcome = outcome


class AggregateOutcomeIcon:
    """
    See: https://www.octoprobe.org/testbed_micropython/design/50_reports.html#outcomes

    When testresults of many different tests and testresults are aggregated, this rule applies:

    The aggregated outcome is the worst of all outcomes.
    """

    def __init__(self, list_outcomes: list[EnumOutcomeIcon] | None = None) -> None:
        self.outcome = EnumOutcomeIcon.PASSED
        if list_outcomes is not None:
            for outcome in list_outcomes:
                self.push(outcome)

    def push(self, outcome: EnumOutcomeIcon) -> None:
        if outcome.severity > self.outcome.severity:
            self.outcome = outcome


HTML_STYLE = """
body {
    font-family: 'Arial', Verdana, sans-serif;
    font-size: 14px;
}
table, th, td {
  border: 1px solid black;
  border-collapse: collapse;
  padding: 4px;
}
th, td {
  text-align: center;
}
td.left {
  /* The leftmost non-dynamic columns, for example the test name */
  text-align: left;
}
th {
  background-color: #eef3f8;
}
a.icon-link {
  text-decoration: none;
}
/* Unicode symbol rendered bigger */
.icon-big {
  font-size: 1.3em;
  line-height: 1;
}
/* Rotate text by 90 degrees.
   Applied to a <span> inside the cell: the cell keeps its normal
   writing-mode, so 'text-align: center' centers the span horizontally. */
.rot90 {
  display: inline-block;
  writing-mode: vertical-rl;
  transform: rotate(180deg);
  white-space: nowrap;
}
/* The cell containing rotated text.
   The rotated text reads bottom to top: 'bottom' aligns the start of the text. */
th.rot90-cell {
  vertical-align: bottom;
}
summary {
  cursor: pointer;
}
summary.fut {
  font-size: 1.17em;
  margin: 1em 0;
}
summary.testrunspec {
  margin: 0.5em 0;
}
"""

HTML_SCRIPT_OPEN_DETAILS = """
// Open all <details> containing the anchor - the anchor would not be visible otherwise.
function openDetailsForHash() {
    if (!location.hash) {
        return;
    }
    const target = document.getElementById(decodeURIComponent(location.hash.substring(1)));
    if (target === null) {
        return;
    }
    for (let e = target; e !== null; e = e.parentElement) {
        if (e.tagName === "DETAILS") {
            e.open = true;
        }
    }
    target.scrollIntoView();
}
window.addEventListener("hashchange", openDetailsForHash);
window.addEventListener("DOMContentLoaded", openDetailsForHash);
"""


def link(
    label: str,
    href: str,
    title: str | None = None,
    *,
    cls: str | None = None,
) -> tags.a:
    """
    A link which opens in a new tab.
    """
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    if cls:
        kwargs["cls"] = cls
    return tags.a(label, href=href, target="_blank", rel="noopener", **kwargs)
