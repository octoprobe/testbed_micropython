from dominate import tags

from testbed_micropython.report_test import util_dominate_table


def test_iter_colums() -> None:
    columns = [
        ("a", 1),
        ("a", 2),
        ("b", 3),
        (None, 4),
        (None, 5),
        ("a", 6),
    ]

    result = list(util_dominate_table.iter_colums(columns=columns, key=lambda c: c[0]))

    assert result == [
        (columns[0], 2),
        (columns[2], 1),
        (columns[3], 1),
        (columns[4], 1),
        (columns[5], 1),
    ]
    assert [str(tags.th(column[1], colspan=span)) for column, span in result] == [
        '<th colspan="2">1</th>',
        '<th colspan="1">3</th>',
        '<th colspan="1">4</th>',
        '<th colspan="1">5</th>',
        '<th colspan="1">6</th>',
    ]


def test_iter_colums_empty() -> None:
    assert list(util_dominate_table.iter_colums(columns=[], key=lambda c: c)) == []
