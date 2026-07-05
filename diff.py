"""
diff.py — line-by-line diff between two versions of text, built with a
classic dynamic programming algorithm: Longest Common Subsequence (LCS).

Read OVERVIEW.md, Milestone 7, before this file.
"""


def _lcs_table(a: list[str], b: list[str]) -> list[list[int]]:
    """table[i][j] = length of the LCS of a[i:] and b[j:].
    Filled in from the bottom-right corner backwards so that table[i][j]
    can be computed purely from table[i+1][j], table[i][j+1], and
    table[i+1][j+1], which are always already known by the time we need them."""
    n, m = len(a), len(b)
    table = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if a[i] == b[j]:
                table[i][j] = 1 + table[i + 1][j + 1]
            else:
                table[i][j] = max(table[i + 1][j], table[i][j + 1])
    return table


def diff_lines(a: list[str], b: list[str]) -> list[tuple[str, str]]:
    """Returns a list of (tag, line) pairs, tag in {' ', '-', '+'} meaning
    unchanged / removed-from-a / added-in-b - in the style of a unified diff.

    We walk the LCS table from the top-left: whenever the current lines in
    a and b match, that line is part of the shared subsequence (unchanged).
    When they don't match, we look at which neighboring cell has the
    longer remaining LCS to decide whether to record this as a deletion
    (advance through a) or an insertion (advance through b)."""
    table = _lcs_table(a, b)
    i = j = 0
    result = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            result.append((" ", a[i]))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            result.append(("-", a[i]))
            i += 1
        else:
            result.append(("+", b[j]))
            j += 1
    while i < len(a):
        result.append(("-", a[i]))
        i += 1
    while j < len(b):
        result.append(("+", b[j]))
        j += 1
    return result


def format_diff(a_lines: list[str], b_lines: list[str]) -> str:
    out = [f"{tag} {line}" for tag, line in diff_lines(a_lines, b_lines)]
    return "\n".join(out)
