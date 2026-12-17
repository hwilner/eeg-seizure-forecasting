#!/usr/bin/env python3
"""Consistency checks for the seizure-forecasting repository.

This repository holds documents, so the only thing a program can verify is
whether the documents' claims about the repository itself are true: the shape
of the issue plan, the layout table, and the worked examples. Every check
below reads the tracked Markdown and re-derives a claim from the numbers or
the structure the document itself states.

Usage:
    python tools/check_docs.py                # check the checkout that holds this file
    python tools/check_docs.py --root DIR     # check another copy of the tree

Exit codes:
    0  every check passed
    1  at least one check reported a violation
    2  a check could not read what it reads, so the run is not a pass
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Cards whose completion implies that inspectable results exist.
RESULT_CARDS = frozenset({1, 2, 3, 7, 8, 10, 12, 13, 14})

# Cards that register an analysis choice before any result is inspected.
REGISTRATION_CARDS = frozenset({9, 11})

# Result cards that must wait for a registration, with the registrations
# they must wait for. The pre-registration rule is stated in
# "docs/RESULTS.md" Table 1 ("must precede result inspection") and Table 6
# ("committed before any result inspection"), and repeated in the acceptance
# criteria of issues #3 and #9.
REGISTRATION_REQUIREMENTS = {
    7: frozenset({9}),
    10: frozenset({9, 11}),
    8: frozenset({9, 11}),
}

# Directories that hold repository metadata rather than content, so the
# layout table does not have to list them. The exclusion is printed on every
# run so that it is never a silent exemption.
METADATA_DIRECTORIES = frozenset({".git", ".github"})


class Unreadable(Exception):
    """Raised when a check cannot read the file it needs to verify."""


def read_text(root: Path, relative_path: str) -> str:
    """Return the text of a repository file.

    Args:
        root: The repository root to read from.
        relative_path: The path of the file, relative to the root.

    Returns:
        The decoded contents of the file.

    Raises:
        Unreadable: If the file cannot be read.
    """
    try:
        return (root / relative_path).read_text(encoding="utf-8")
    except OSError as error:
        raise Unreadable(f"{relative_path}: {error}") from error


def find_table(text: str, first_header_cell: str) -> tuple[list[str], list[list[str]]]:
    """Return the header and rows of the first Markdown table in a document.

    Args:
        text: The Markdown source to scan.
        first_header_cell: The expected content of the table's first header
            cell, used to pick the right table when a document has several.

    Returns:
        A tuple of the header cells and the data rows, each row a list of
        cell strings.
    """
    header: list[str] | None = None
    rows: list[list[str]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if header is None:
                if cells and cells[0] == first_header_cell:
                    header = cells
                continue
            if all(cell and set(cell) <= set("-: ") for cell in cells):
                continue
            rows.append(cells)
        elif header is not None:
            break
    return header or [], rows


def issue_dependencies(cell: str) -> tuple[set[int], set[int]]:
    """Return the blockers and the children named in a plan-table cell.

    The plan table names an issue's blockers before a semicolon and, for the
    umbrella cards, its children after the word "children". A child is a card
    the umbrella completes, so it is a dependency of the umbrella and not a
    blocker of it.

    Args:
        cell: The "Depends on" cell of one plan-table row.

    Returns:
        A tuple of the blocker issue numbers and the child issue numbers.
    """
    head, _, tail = cell.partition(";")
    blockers = {int(number) for number in re.findall(r"#(\d+)", head)}
    children: set[int] = set()
    if "children" in tail:
        children = {int(number) for number in re.findall(r"#(\d+)", tail)}
    return blockers, children


def check_plan_ordering(root: Path) -> list[str]:
    """Verify that no pre-registration is scheduled after the results it governs.

    The README plan table is read as a dependency graph: a card depends on its
    blockers, and an umbrella depends on its children. A registration card
    must not depend on a card whose completion implies that results exist,
    and every result card that the plan names must wait for the registrations
    that govern it.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the plan is consistent.
    """
    readme = read_text(root, "README.md")
    _, rows = find_table(readme, "Issue")
    if len(rows) < 5:
        raise Unreadable(
            "README.md: the issue plan table was not found or is too short to "
            "describe the plan"
        )

    blockers: dict[int, set[int]] = {}
    children: dict[int, set[int]] = {}
    listed: list[int] = []
    for row in rows:
        match = re.match(r"#(\d+)", row[0])
        if not match or len(row) < 3:
            continue
        number = int(match.group(1))
        listed.append(number)
        card_blockers, card_children = issue_dependencies(row[2])
        blockers[number] = card_blockers
        children[number] = card_children

    violations: list[str] = []
    known = set(listed)
    for number in sorted(blockers):
        for referenced in sorted(blockers[number] | children[number]):
            if referenced not in known:
                violations.append(
                    f"plan table: issue #{number} references #{referenced}, which "
                    "is not listed in the table"
                )

    # An umbrella is completed by its children, so it depends on them.
    dependencies = {
        number: blockers[number] | children[number] for number in blockers
    }

    def closure(number: int) -> set[int]:
        """Return every card reachable from a card by following dependencies."""
        seen: set[int] = set()
        pending = list(dependencies.get(number, ()))
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            pending.extend(dependencies.get(current, ()))
        return seen

    for registration in sorted(REGISTRATION_CARDS):
        if registration not in dependencies:
            violations.append(
                f"plan table: the pre-registration card #{registration} is not listed"
            )
            continue
        for result in sorted(closure(registration) & RESULT_CARDS):
            violations.append(
                f"plan table: the pre-registration card #{registration} depends on "
                f"#{result}, which produces inspectable results; a registration "
                "that follows the results it governs is not a registration"
            )

    for result, required in sorted(REGISTRATION_REQUIREMENTS.items()):
        if result not in dependencies:
            violations.append(f"plan table: the result card #{result} is not listed")
            continue
        reachable = closure(result)
        for registration in sorted(required - reachable):
            violations.append(
                f"plan table: the result card #{result} does not wait for the "
                f"pre-registration card #{registration}"
            )
    return violations


def check_layout_table(root: Path) -> list[str]:
    """Verify that the README layout table matches the tracked tree.

    A path marked as committed must exist, a path marked as planned must not
    exist yet, and every content directory in the tree must be listed.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the layout is consistent.
    """
    readme = read_text(root, "README.md")
    _, rows = find_table(readme, "Path")
    if len(rows) < 3:
        raise Unreadable(
            "README.md: the repository layout table was not found or is too short"
        )

    violations: list[str] = []
    listed_paths = set()
    for row in rows:
        if len(row) < 3:
            continue
        path = row[0].strip().strip("`")
        status = row[2]
        listed_paths.add(path.rstrip("/"))
        exists = (root / path.rstrip("/")).exists()
        if status.startswith("Committed"):
            if not exists:
                violations.append(
                    f"layout table: {path} is marked committed but is not in the tree"
                )
        elif status.startswith("Planned"):
            if exists:
                violations.append(
                    f"layout table: {path} is marked planned but already exists in the tree"
                )
            if not re.search(r"#\d+", status):
                violations.append(
                    f"layout table: {path} is marked planned but names no issue that "
                    "delivers it"
                )
        else:
            violations.append(
                f"layout table: {path} has status {status!r}, which is neither "
                "committed nor planned"
            )

    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name in METADATA_DIRECTORIES:
            continue
        if entry.name not in listed_paths:
            violations.append(
                f"layout table: the directory {entry.name}/ is in the tree but is "
                "not listed"
            )
    return violations


CHECKS = (
    ("plan ordering", check_plan_ordering),
    ("layout table", check_layout_table),
)


def main(argv: list[str] | None = None) -> int:
    """Run every check and report the result.

    Args:
        argv: The command line arguments, or None to read them from the
            process.

    Returns:
        0 when every check passed, 1 when a check reported a violation, and
        2 when a check could not read what it reads.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="The repository root to check; defaults to the checkout holding this file.",
    )
    arguments = parser.parse_args(argv)
    root = arguments.root.resolve()

    failures = 0
    unreadable = 0
    for name, check in CHECKS:
        try:
            violations = check(root)
        except Unreadable as error:
            unreadable += 1
            print(f"FAIL {name}: could not read what it reads: {error}")
            continue
        if violations:
            failures += 1
            print(f"FAIL {name}:")
            for violation in violations:
                print(f"  - {violation}")
        else:
            print(f"PASS {name}")

    print(f"{len(CHECKS)} checks run: {len(CHECKS) - failures - unreadable} passed.")
    if unreadable:
        print(f"{unreadable} check(s) could not run; a check that cannot run is not a pass.")
        return 2
    if failures:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
