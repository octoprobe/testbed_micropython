"""
Merge neighbouring equal table cells using colspan / rowspan.

Inspired by 'render_testruns()' in
testbed_micropython_reports/experiments/report_dominate/demoreport_b_dominate.py
"""

from __future__ import annotations

import collections.abc
import itertools


def spans[T](
    *,
    items: collections.abc.Iterable[T],
    key: collections.abc.Callable[[T], collections.abc.Hashable | None],
) -> list[int]:
    """
    Group neighbouring items with equal 'key'.

    Returns the span for every item:
    * >= 1: The first item of a group: render the cell with this span.
    * 0: The item is covered by a previous cell: do NOT render a cell.

    'key' returning None: This item is never merged.

    Example: items=["a", "a", "b", None, None]
    Returns: [2, 0, 1, 1, 1]
    """

    def merge_key(item: T) -> object:
        k = key(item)
        if k is None:
            # A unique key: Never merge
            return object()
        return k

    result: list[int] = []
    for _key, group_iter in itertools.groupby(items, key=merge_key):
        count = len(list(group_iter))
        result.append(count)
        result.extend([0] * (count - 1))
    return result


def iter_colums[T](
    *,
    columns: collections.abc.Sequence[T],
    key: collections.abc.Callable[[T], collections.abc.Hashable | None],
) -> collections.abc.Iterator[tuple[T, int]]:
    """
    Yield the first column of each group and its colspan attribute.
    """
    column_spans = spans(items=columns, key=key)
    for column, span in zip(columns, column_spans, strict=True):
        assert span > 1
        if span > 0:
            yield column, span


def rowspan(span: int) -> dict[str, str]:
    """
    The attributes for a cell spanning 'span' rows.
    Usage: tags.td(text, **rowspan(span))
    """
    assert span >= 1
    return {"rowspan": str(span)} if span > 1 else {}
