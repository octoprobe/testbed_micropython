from __future__ import annotations

FORMAT_HTTP_STARTED_AT = "%Y-%m-%d %H:%M"
"""
Used on the html-page on the report
"""

TIME_FORMAT = "%Y-%m-%d_%H-%M-%S%z"


def patch_time_format(time_str: str) -> str:
    time_str = time_str.replace("-CET", "+0100")
    time_str = time_str.replace("-CEST", "+0200")
    return time_str


FILENAME_CONTEXT_JSON = "context.json"

FILENAME_CONTEXT_TESTGROUP_JSON = "context_testgroup.json"
FILENAME_OCTOPROBE_SUMMARY_REPORT_STEM = "octoprobe_summary_report"
FILENAME_OCTOPROBE_PR_REPORT_STEM = "octoprobe_pr_report"
FILENAME_OCTOPROBE_DETAIL_REPORT_STEM = "octoprobe_detail_report"
FILENAME_OCTOPROBE_DETAIL_REPORT_INCLUDE = "octoprobe_detail_report_include.html"
"""
A html fragment (no <html>, no <body>): The header of the summary report.
Included by the detail report: testbed_micropython_reports/app/templates/octoprobe_detail_report.html
"""

SKIP_OCTOPROBE_SUMMARY_REPORT = True
"""
Do NOT create the summary report.
"""

PREFIX_ANCHOR = "anchor_"


def anchor_fut(*, fut: str) -> str:
    """
    Example: anchor_fut_FUT_MCU_ONLY
    """
    return f"{PREFIX_ANCHOR}fut_{fut}"


def anchor_testrunspec(*, label: str) -> str:
    """
    Example: anchor_testrunspec_RUN-NATMODTESTS
    """
    return f"{PREFIX_ANCHOR}testrunspec_{label}"


GITHUB_EVENT = "workflow_dispatch"
GITHUB_PREFIX = "github_"
"""
This corresponds to
  .github/workflows/selfhosted_testrun.yml
    --label='github_${{ github.workflow }}_${{ github.run_number }}'
"""

URL_REPORTS = "https://reports.octoprobe.org"
URL_REPORTS_UPLOAD = "https://reports.octoprobe.org/upload"
URL_REPORTS_STATUS = "https://reports.octoprobe.org/status"
URL_DOCS_PR_REPORT = "https://www.octoprobe.org/testbed_micropython/pr_report/"

if True:
    GITHUB_WORKFLOW = "selfhosted_testrun"  # .yaml may be omitted
    GITHUB_REPO = "octoprobe/testbed_micropython"
else:
    GITHUB_WORKFLOW = "testbed_micropython"  # .yaml may be omitted
    GITHUB_REPO = "octoprobe/testbed_micropython_runner_obsolete"


def seconds_to_duration(seconds: int) -> str:
    """
    Format nicely like 5h 10min

    seconds = 7975  # 2h, 12min, 55sec
    """
    assert isinstance(seconds, int)

    def split(value: int) -> list[int]:
        if value < 60:
            return [value]
        return split(value // 60) + [value % 60]

    def split2(seconds: int) -> list[int]:
        h = seconds // 3600
        seconds -= h * 3600
        m = seconds // 60
        seconds -= m * 60
        return [h, m, seconds]

    h, m, _s = split2(seconds)
    text = f"{h}h " if h > 0 else ""
    text += f"{m}min"

    return text
