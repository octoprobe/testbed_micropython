"""
Notify the reports server about the progress of a testrun.

The reports server (https://reports.octoprobe.org) forwards the status
to the browsers displaying the reports via websocket.
"""

from __future__ import annotations

import logging

import requests

logger = logging.getLogger(__name__)

TIMEOUT_S = 2.0


def notif_status(*, url: str, label: str | None, progress: str) -> None:
    """
    Example: https://reports.octoprobe.org/status?label=github_selfhosted_testrun_876&progress=hello-status
    Example: curl -G https://reports.octoprobe.org/status --data-urlencode "label=github_selfhosted_testrun_876" --data-urlencode "progress=hello status"
    A failing notification is logged but never aborts the testrun.
    """
    if label is None or url == "":
        return
    try:
        response = requests.get(
            url,
            params={"label": label, "progress": progress},
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
    except requests.RequestException as e:
        logger.warning(f"notif_status({url}): {e!r}")
