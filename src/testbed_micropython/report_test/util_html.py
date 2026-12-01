from __future__ import annotations

import dataclasses
import enum

from dominate import tags


class IconTopic(enum.StrEnum):
    TEST_OUTCOME = "Test outcome"
    TEST_RUN = "Test run"


@dataclasses.dataclass(frozen=True, slots=True)
class _IconSpec:
    topic: IconTopic
    term: str
    icon: str
    comment: str


class Icon(enum.Enum):
    """
    The terms and icons used in the reports.
    See: testbed_micropython_reports/experiments/report_formats/AGENT_report_design.md
    """

    PASSED = _IconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="passed",
        icon="☀️",
        comment="One or more tests passed.",
    )
    FLAKY = _IconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="flaky",
        icon="🌦️",
        comment="Some tests passed, others failed.",
    )
    FAILED = _IconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="failed",
        icon="🌧️",
        comment="All tests failed.",
    )
    SKIPPED = _IconSpec(
        topic=IconTopic.TEST_OUTCOME,
        term="skipped",
        icon="↷",
        comment="All tests failed.",
    )
    RUN_SUCCESS = _IconSpec(
        topic=IconTopic.TEST_RUN,
        term="success",
        icon="🔵",
        comment="The test could be executed successfuly. The test outcome is valid.",
    )
    RUN_ERROR = _IconSpec(
        topic=IconTopic.TEST_RUN,
        term="error",
        icon="🔴",
        comment="Test test could not be executed. For example the flashing failed. There is NO test outcome.",
    )

    def topic(self) -> IconTopic:
        return self.value.topic

    def term(self) -> str:
        """
        Example: 'passed', 'flaky'
        Not called 'name()' as this would shadow 'Enum.name'.
        """
        return self.value.term

    def comment(self) -> str:
        return self.value.comment

    def icon(self) -> str:
        return self.value.icon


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
"""


def link(label: str, href: str, title: str | None = None) -> tags.a:
    """
    A link which opens in a new tab.
    """
    kwargs: dict[str, str] = {}
    if title:
        kwargs["title"] = title
    return tags.a(label, href=href, target="_blank", rel="noopener", **kwargs)
