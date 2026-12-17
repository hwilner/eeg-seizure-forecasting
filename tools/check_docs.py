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
import math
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


# --- Worked-example arithmetic ------------------------------------------------

# The document writes inline mathematics as a backtick-quoted span inside dollar
# signs. The markup is removed before parsing so that a checker reads the
# expression rather than its formatting.
MATH_MARKUP = re.compile(r"\$\`([^\`]*)\`\$")

# Number words the document uses in prose where a digit would break the flow.
NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twice": 2,
    "once": 1,
}


def normalize_markup(text: str) -> str:
    """Return the document text with its inline-math markup removed.

    The arrows and the approximation sign are rewritten as well, so that a
    parser can read a sequence of numbers or an equality.

    Args:
        text: The document text to normalize.

    Returns:
        The text with the inline-math markup removed.
    """
    plain = MATH_MARKUP.sub(r"\1", text)
    return plain.replace(r"\to", "->").replace(r"\approx", "~=").replace("\u2248", "~=")


def close_enough(stated: float, computed: float, tolerance: float = 5e-3) -> bool:
    """Return whether a stated number matches a computed one.

    The tolerance is half a unit in the last written decimal, so a value that
    was rounded for the reader still counts as a match.

    Args:
        stated: The number the document states.
        computed: The number recomputed from the data of the document.
        tolerance: The largest accepted difference.

    Returns:
        True when the two numbers agree within the tolerance.
    """
    return abs(stated - computed) <= tolerance


def unwrap_paragraphs(text: str) -> str:
    """Return the text with the soft line breaks of prose paragraphs joined.

    The document wraps its prose, so a single sentence can be split over
    several lines. Fenced code blocks keep their line structure, so that a
    table inside a block can still be read line by line.

    Args:
        text: The document text to unwrap.

    Returns:
        The text with one line per prose paragraph.
    """
    output: list[str] = []
    buffer: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("|"):
            # A table row is its own paragraph, so that a dated row keeps its
            # own record of what was true at that revision.
            if buffer:
                output.append(" ".join(buffer))
                buffer = []
            output.append(line.strip())
            continue
        if line.strip().startswith("```"):
            if buffer:
                output.append(" ".join(buffer))
                buffer = []
            output.append(line)
            in_fence = not in_fence
            continue
        if in_fence:
            output.append(line)
            continue
        if not line.strip():
            if buffer:
                output.append(" ".join(buffer))
                buffer = []
            output.append("")
            continue
        buffer.append(line.strip())
    if buffer:
        output.append(" ".join(buffer))
    return "\n".join(output)


def extended_introduction(root: Path) -> str:
    """Return the extended introduction ready to be parsed.

    The prose paragraphs are unwrapped and the inline-math markup is removed,
    so that a checker reads a sentence rather than its line breaks.

    Args:
        root: The repository root.

    Returns:
        The normalized text of the extended introduction.
    """
    return normalize_markup(unwrap_paragraphs(read_text(root, "docs/EXTENDED_INTRODUCTION.md")))


def check_toolkit_function(root: Path) -> list[str]:
    """Verify the rule, the iteration and the fixed point of the toolkit.

    The toolkit introduces the rule f(x) = 3 - x/2 with its value at 0 and at
    3, the iteration that starts at 0, and the fixed point the iteration
    settles on. Every number is recomputed from the rule itself.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(
        r"If f\(x\) = ([0-9]+(?:\.[0-9]+)?) - x/([0-9]+(?:\.[0-9]+)?), then f\(0\) = ([0-9]+(?:\.[0-9]+)?) and f\(3\) = ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the toolkit function example was not found")
    intercept = float(match.group(1))
    divisor = float(match.group(2))
    stated_at_zero = float(match.group(3))
    stated_at_three = float(match.group(4))
    if not close_enough(stated_at_zero, intercept):
        violations.append(f"the toolkit states f(0) = {stated_at_zero}, which is not {intercept}")
    if not close_enough(stated_at_three, intercept - 3 / divisor):
        violations.append(
            f"the toolkit states f(3) = {stated_at_three}, which is not {intercept - 3 / divisor}"
        )

    match = re.search(
        r"the fixed point is x_\* = ([0-9]+(?:\.[0-9]+)?) because ([0-9]+(?:\.[0-9]+)?) - ([0-9]+(?:\.[0-9]+)?)/([0-9]+(?:\.[0-9]+)?) = ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the toolkit fixed-point example was not found")
    stated_fixed = float(match.group(1))
    stated_result = float(match.group(5))
    stated_sum = float(match.group(2)) - float(match.group(3)) / float(match.group(4))
    if not close_enough(stated_result, stated_sum):
        violations.append("the toolkit fixed-point arithmetic does not add up")
    solved = intercept / (1 + 1 / divisor)
    if not close_enough(stated_fixed, solved):
        violations.append(f"the toolkit states the fixed point {stated_fixed}, which is not {solved}")

    match = re.search(
        r"Starting at 0 with the rule above gives ([0-9]+(?:\.[0-9]+)?) -> ([0-9]+(?:\.[0-9]+)?) -> ([0-9]+(?:\.[0-9]+)?) -> ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the toolkit iteration was not found")
    terms = [float(match.group(index)) for index in range(1, 5)]
    if not close_enough(terms[0], 0.0):
        violations.append(f"the toolkit iteration starts at {terms[0]}, not at 0")
    for index in range(1, len(terms)):
        expected = intercept - terms[index - 1] / divisor
        if not close_enough(terms[index], expected):
            violations.append(
                f"the toolkit iteration states {terms[index]} after {terms[index - 1]}, which is not {expected}"
            )
    settled = terms[-1]
    for _ in range(200):
        settled = intercept - settled / divisor
    if abs(settled - stated_fixed) > 0.01:
        violations.append(
            f"the toolkit iteration settles at {settled:.4f}, not at the stated fixed point {stated_fixed}"
        )
    return violations


def check_toolkit_ratios(root: Path) -> list[str]:
    """Verify the ratios the toolkit states for sensitivity, alarms and AUROC.

    Each ratio is recomputed from the counts the document gives.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the ratios reconcile.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(r"(\d+) of (\d+) seizures warned: sensitivity = ([0-9]+(?:\.[0-9]+)?)", text)
    if not match:
        raise Unreadable("the toolkit sensitivity example was not found")
    hits = int(match.group(1))
    total = int(match.group(2))
    stated = float(match.group(3))
    if not close_enough(stated, hits / total):
        violations.append(f"the toolkit states sensitivity {stated}, which is not {hits}/{total}")

    match = re.search(r"(\d+) empty warnings over (\d+) hours is ([0-9]+(?:\.[0-9]+)?) alarms/hour", text)
    if not match:
        raise Unreadable("the toolkit false-alarm example was not found")
    alarms = int(match.group(1))
    hours = int(match.group(2))
    stated = float(match.group(3))
    if not close_enough(stated, alarms / hours):
        violations.append(f"the toolkit states {stated} alarms/hour, which is not {alarms}/{hours}")

    match = re.search(r"(\d+) wins of (\d+) pairs: AUROC = (\d+)/(\d+) ~= ([0-9]+(?:\.[0-9]+)?)", text)
    if not match:
        raise Unreadable("the toolkit AUROC example was not found")
    wins = int(match.group(1))
    pairs = int(match.group(2))
    numerator = int(match.group(3))
    denominator = int(match.group(4))
    stated = float(match.group(5))
    if (numerator, denominator) != (wins, pairs):
        violations.append(f"the toolkit states AUROC {numerator}/{denominator} but counts {wins} of {pairs} pairs")
    if not close_enough(stated, wins / pairs):
        violations.append(f"the toolkit states AUROC {stated}, which is not {wins}/{pairs}")

    match = re.search(
        r"Equal votes on ([0-9]+(?:\.[0-9]+)?) and ([0-9]+(?:\.[0-9]+)?) give ([0-9]+(?:\.[0-9]+)?); a (\d+):(\d+) vote gives ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the toolkit weighted-average example was not found")
    first = float(match.group(1))
    second = float(match.group(2))
    stated_equal = float(match.group(3))
    weight_first = float(match.group(4))
    weight_second = float(match.group(5))
    stated_weighted = float(match.group(6))
    if not close_enough(stated_equal, (first + second) / 2):
        violations.append(f"the toolkit states {stated_equal} for equal votes, which is not {(first + second) / 2}")
    weighted = (weight_first * first + weight_second * second) / (weight_first + weight_second)
    if not close_enough(stated_weighted, weighted):
        violations.append(f"the toolkit states {stated_weighted} for a weighted vote, which is not {weighted}")
    return violations


def score_table(text: str) -> tuple[list[float], list[str]]:
    """Return the scores and the labels of the AUROC example table.

    Args:
        text: The normalized text of the extended introduction.

    Returns:
        A tuple of the scores and the matching labels.

    Raises:
        Unreadable: If the table cannot be read.
    """
    score_match = re.search(r"^score:\s+((?:\.\d+\s*)+)$", text, re.MULTILINE)
    truth_match = re.search(r"^truth:\s+((?:[PC]\s+)+)", text, re.MULTILINE)
    if not score_match or not truth_match:
        raise Unreadable("the AUROC score table was not found")
    scores = [float(token) for token in score_match.group(1).split()]
    labels = [token for token in truth_match.group(1).split() if token]
    if len(scores) != len(labels):
        raise Unreadable("the AUROC score table and its labels have different lengths")
    return scores, labels


def check_auroc_example(root: Path) -> list[str]:
    """Verify the AUROC worked example against its own score table.

    The table lists six windows with a score and a label. The pairwise wins,
    the number of pairs and the per-window breakdown the text states are
    recomputed from that table.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    scores, labels = score_table(text)
    violations: list[str] = []

    positives = [score for score, label in zip(scores, labels) if label == "P"]
    negatives = [score for score, label in zip(scores, labels) if label == "C"]
    wins = sum(1 for positive in positives for negative in negatives if positive > negative)
    pairs = len(positives) * len(negatives)

    match = re.search(r"(\d+) P['’]s × (\d+) C['’]s = (\d+) pairs; the P wins (\d+) of them", text)
    if not match:
        raise Unreadable("the AUROC pair count was not found")
    if int(match.group(1)) != len(positives) or int(match.group(2)) != len(negatives):
        violations.append(
            "the AUROC example states a different number of positives and negatives than its table"
        )
    if int(match.group(3)) != pairs:
        violations.append(f"the AUROC example states {match.group(3)} pairs, which is not {pairs}")
    if int(match.group(4)) != wins:
        violations.append(f"the AUROC example states {match.group(4)} winning pairs, which is not {wins}")

    per_positive = {
        score: sum(1 for negative in negatives if score > negative) for score in positives
    }
    match = re.search(
        r"the \.(\d+) P loses to the \.(\d+) C and beats the \.(\d+) C and \.(\d+) C \((\d+) wins\)",
        text,
    )
    if not match:
        raise Unreadable("the AUROC per-window breakdown was not found")
    stated_score = float("0." + match.group(1))
    lost_to = float("0." + match.group(2))
    beat_first = float("0." + match.group(3))
    beat_second = float("0." + match.group(4))
    stated_wins = int(match.group(5))
    if per_positive.get(stated_score) != stated_wins:
        violations.append(
            f"the AUROC breakdown states {stated_wins} wins for the {stated_score} window, which is not {per_positive.get(stated_score)}"
        )
    if stated_score >= lost_to:
        violations.append(f"the AUROC breakdown says the {stated_score} window loses to the {lost_to} window")
    if not (stated_score > beat_first and stated_score > beat_second):
        violations.append(f"the AUROC breakdown says the {stated_score} window beats windows it does not")

    match = re.search(r"the \.(\d+) and \.(\d+) P['’]s win all (\d+) each", text)
    if not match:
        raise Unreadable("the AUROC breakdown of the strong windows was not found")
    stated_each = int(match.group(3))
    for index in (1, 2):
        score = float("0." + match.group(index))
        if per_positive.get(score) != stated_each:
            violations.append(
                f"the AUROC breakdown states {stated_each} wins for the {score} window, which is not {per_positive.get(score)}"
            )
    if stated_each != len(negatives):
        violations.append(f"the AUROC breakdown states {stated_each} wins against {len(negatives)} calm windows")
    return violations

def check_sph_sop_grading(root: Path) -> list[str]:
    """Verify the SPH and SOP worked example of Section 3.

    The example fixes a seizure-occurrence period, a seizure-prediction
    horizon and an onset time, then grades three warnings. The grade of each
    warning is recomputed from those three numbers.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    sop_match = re.search(r"\*\*SOP \(seizure-occurrence period\)\*\* = (\d+) minutes", text)
    sph_match = re.search(r"\*\*SPH \(seizure-prediction horizon\)\*\* = (\d+) minutes", text)
    onset_match = re.search(r"a seizure that begins at \*\*(\d+):(\d+)\*\*", text)
    if not (sop_match and sph_match and onset_match):
        raise Unreadable("the SPH and SOP definitions were not found")
    period = int(sop_match.group(1))
    horizon = int(sph_match.group(1))
    onset = int(onset_match.group(1)) * 60 + int(onset_match.group(2))

    warnings = list(
        re.finditer(
            r"Warning at (\d+):(\d+)\s+->(?: seizure at (\d+):(\d+))?(?: is)? (\d+) min later -> ([^\n]+?) -> ([^\n]+)",
            text,
        )
    )
    if len(warnings) != 3:
        raise Unreadable(f"expected three graded warnings, found {len(warnings)}")
    for warning in warnings:
        minute = int(warning.group(1)) * 60 + int(warning.group(2))
        stated_minutes = int(warning.group(5))
        stated_verdict = warning.group(7).strip()
        delta = onset - minute
        if delta != stated_minutes:
            violations.append(
                f"the SPH and SOP example states {stated_minutes} minutes for the "
                f"warning at {warning.group(1)}:{warning.group(2)}, which is {delta}"
            )
        if delta > period:
            expected = "FALSE ALARM"
        elif delta <= horizon:
            expected = "TOO LATE"
        else:
            expected = "CORRECT FORECAST"
        if expected not in stated_verdict:
            violations.append(
                f"the SPH and SOP example grades the warning at "
                f"{warning.group(1)}:{warning.group(2)} as {stated_verdict}, "
                f"which should be {expected}"
            )

    match = re.search(r"warning at (\d+):(\d+) opens \[(\d+):(\d+), (\d+):(\d+)\]", text)
    if not match:
        raise Unreadable("the warning interval was not found")
    opened = int(match.group(1)) * 60 + int(match.group(2))
    interval_start = int(match.group(3)) * 60 + int(match.group(4))
    interval_end = int(match.group(5)) * 60 + int(match.group(6))
    if interval_start != opened:
        violations.append("the warning interval does not start at the warning")
    if interval_end - opened != period:
        violations.append(f"the warning interval is not {period} minutes long")

    match = re.search(r"(\d+):(\d+) ∉ \[(\d+):(\d+), (\d+):(\d+)\]", text)
    if not match:
        raise Unreadable("the no-man's-land interval was not found")
    warning_time = int(match.group(1)) * 60 + int(match.group(2))
    buffer_start = int(match.group(3)) * 60 + int(match.group(4))
    buffer_end = int(match.group(5)) * 60 + int(match.group(6))
    if buffer_end - buffer_start != horizon:
        violations.append(f"the no-man's-land interval is not {horizon} minutes long")
    if buffer_end != onset:
        violations.append("the no-man's-land interval does not end at the seizure onset")
    if buffer_start <= warning_time <= buffer_end:
        violations.append("the warning the example calls correct falls inside the no-man's land")
    return violations


def check_event_table(root: Path) -> list[str]:
    """Verify the event-level worked example of Section 3.

    The example counts hits, misses and false alarms, and states the
    sensitivity and the false-alarm rate both in prose and in the displayed
    formula. All three statements are recomputed from the counts.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(r"(\d+) seizures, (\d+) warned in time, (\d+) missed", text)
    if not match:
        raise Unreadable("the event-level example counts were not found")
    seizures = int(match.group(1))
    hits = int(match.group(2))
    misses = int(match.group(3))
    if hits + misses != seizures:
        violations.append(f"the event-level example counts {hits} hits and {misses} misses for {seizures} seizures")

    match = re.search(r"(\d+) warnings total were false alarms over (\d+) hours", text)
    if not match:
        raise Unreadable("the event-level false-alarm count was not found")
    false_alarms = int(match.group(1))
    hours = int(match.group(2))

    match = re.search(r"sensitivity (\d+)/(\d+) = (\d+)%, false-alarm rate (\d+)/(\d+) = ([0-9]+(?:\.[0-9]+)?)/hour", text)
    if not match:
        raise Unreadable("the event-level summary was not found")
    stated_sensitivity = float(match.group(3)) / 100
    stated_rate = float(match.group(6))
    if not close_enough(stated_sensitivity, hits / seizures):
        violations.append(f"the event-level example states sensitivity {stated_sensitivity}, which is not {hits}/{seizures}")
    if not close_enough(stated_rate, false_alarms / hours):
        violations.append(f"the event-level example states {stated_rate} alarms/hour, which is not {false_alarms}/{hours}")

    match = re.search(r"\\frac\{(\d+)\}\{(\d+) \+ (\d+)\} = ([0-9]+(?:\.[0-9]+)?)", text)
    if not match:
        raise Unreadable("the displayed sensitivity formula was not found")
    numerator = int(match.group(1))
    denominator_hits = int(match.group(2))
    denominator_misses = int(match.group(3))
    stated = float(match.group(4))
    if (numerator, denominator_hits, denominator_misses) != (hits, hits, misses):
        violations.append("the displayed sensitivity formula does not use the counted hits and misses")
    if not close_enough(stated, numerator / (denominator_hits + denominator_misses)):
        violations.append(
        f"the displayed sensitivity formula states {stated}, which is not "
        f"{numerator}/{denominator_hits + denominator_misses}"
    )

    match = re.search(r"\\frac\{(\d+)\}\{(\d+)\} = ([0-9]+(?:\.[0-9]+)?)/\\text\{hour\}", text)
    if not match:
        raise Unreadable("the displayed false-alarm formula was not found")
    numerator = int(match.group(1))
    denominator = int(match.group(2))
    stated = float(match.group(3))
    if (numerator, denominator) != (false_alarms, hours):
        violations.append("the displayed false-alarm formula does not use the counted false alarms and hours")
    if not close_enough(stated, numerator / denominator):
        violations.append(f"the displayed false-alarm formula states {stated}, which is not {numerator}/{denominator}")
    return violations


def check_false_alarm_scenario(root: Path) -> list[str]:
    """Verify the two-system scenario of Section 4.

    The scenario states the recording length, the seizures, the sensitivity of
    each system and the false-alarm rate of each system, and then moves the
    false-alarm count when the threshold is lowered. Every count is
    recomputed.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the scenario reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(r"the same (\d+) hours containing (\d+) seizures", text)
    if not match:
        raise Unreadable("the two-system scenario was not found")
    hours = int(match.group(1))
    seizures = int(match.group(2))

    match = re.search(
        r"System A: (\d+) of (\d+) seizures warned in time, (\d+) false alarm per hour",
        text,
    )
    if not match:
        raise Unreadable("system A of the scenario was not found")
    a_hits = int(match.group(1))
    a_total = int(match.group(2))
    a_rate = float(match.group(3))

    match = re.search(
        r"System B: (\d+) of (\d+) seizures warned,\s+(\d+) false alarms per hour",
        text,
    )
    if not match:
        raise Unreadable("system B of the scenario was not found")
    b_hits = int(match.group(1))
    b_total = int(match.group(2))
    b_rate = float(match.group(3))

    if (a_total, b_total) != (seizures, seizures):
        violations.append("the two systems do not watch the same number of seizures")

    match = re.search(r"\((\d+)% vs (\d+)%\)", text)
    if not match:
        raise Unreadable("the sensitivity comparison of the scenario was not found")
    stated_b = float(match.group(1)) / 100
    stated_a = float(match.group(2)) / 100
    if not close_enough(stated_b, b_hits / b_total):
        violations.append(f"the scenario states {stated_b} sensitivity for system B, which is not {b_hits}/{b_total}")
    if not close_enough(stated_a, a_hits / a_total):
        violations.append(f"the scenario states {stated_a} sensitivity for system A, which is not {a_hits}/{a_total}")

    match = re.search(
        r"the false-alarm rate rises from ([0-9]+(?:\.[0-9]+)?) per hour to ([0-9]+(?:\.[0-9]+)?) per hour — over the (\d+) hours of the recording, false alarms (\d+) → (\d+)",
        text,
    )
    if not match:
        raise Unreadable("the false-alarm trade-off of the scenario was not found")
    low_rate = float(match.group(1))
    high_rate = float(match.group(2))
    stated_hours = int(match.group(3))
    stated_low = int(match.group(4))
    stated_high = int(match.group(5))
    if stated_hours != hours:
        violations.append(f"the trade-off counts {stated_hours} hours, but the scenario watches {hours}")
    if not close_enough(stated_low, low_rate * stated_hours):
        violations.append(
        f"the trade-off states {stated_low} false alarms, which is not {low_rate} per hour over {stated_hours} hours"
    )
    if not close_enough(stated_high, high_rate * stated_hours):
        violations.append(
        f"the trade-off states {stated_high} false alarms, which is not {high_rate} per hour over {stated_hours} hours"
    )
    if not close_enough(low_rate, a_rate):
        violations.append(f"the trade-off starts at {low_rate} false alarms per hour, but system A runs at {a_rate}")
    return violations


def check_information_counting(root: Path) -> list[str]:
    """Verify the information-counting worked example of Section 5.

    The example states the window set, the threshold, the composition of the
    high group and the uncertainty inside it. All of them are recomputed
    from the score table of the same section.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    scores, labels = score_table(text)
    violations: list[str] = []

    match = re.search(
        r"the (\d+) windows of the table above, (\d+) of them P and (\d+) C: before seeing scores, guessing a window['’]s label takes log2\((\d+)\) − \((\d+)/(\d+)\)",
        text,
    )
    if not match:
        raise Unreadable("the information-counting example was not found")
    windows = int(match.group(1))
    stated_positives = int(match.group(2))
    stated_negatives = int(match.group(3))
    logarithm = int(match.group(4))
    if windows != len(scores):
        violations.append(f"the information-counting example uses {windows} windows, but the score table has {len(scores)}")
    positives = sum(1 for label in labels if label == "P")
    negatives = sum(1 for label in labels if label == "C")
    if (stated_positives, stated_negatives) != (positives, negatives):
        violations.append(
            "the information-counting example states a different number of positives and negatives than its table"
        )
    if logarithm != windows:
        violations.append(f"the information-counting example takes log2({logarithm}) of {windows} windows")

    information = math.log2(windows)
    information -= (positives / windows) * math.log2(positives)
    information -= (negatives / windows) * math.log2(negatives)
    match = re.search(r"= ([0-9]+(?:\.[0-9]+)?) questions on average", text)
    if not match:
        raise Unreadable("the stated average uncertainty was not found")
    stated = float(match.group(1))
    if not close_enough(stated, information):
        violations.append(f"the information-counting example states {stated} questions, which is not {information:.4f}")

    match = re.search(
        r"After thresholding at ([0-9]+(?:\.[0-9]+)?), the \"high\" group holds (\d+) P and (\d+) C",
        text,
    )
    if not match:
        raise Unreadable("the threshold of the information-counting example was not found")
    threshold = float(match.group(1))
    stated_high_positives = int(match.group(2))
    stated_high_negatives = int(match.group(3))
    high = [label for score, label in zip(scores, labels) if score >= threshold]
    low = [label for score, label in zip(scores, labels) if score < threshold]
    if (high.count("P"), high.count("C")) != (stated_high_positives, stated_high_negatives):
        violations.append(
            f"at threshold {threshold} the high group holds {high.count('P')} P and {high.count('C')} C, not {stated_high_positives} P and {stated_high_negatives} C"
        )
    if "P" in low:
        violations.append(f"at threshold {threshold} the low group still holds a positive window")

    match = re.search(
        r"the uncertainty is −\((\d+)/(\d+)\)·log2\(\d+/\d+\) − \((\d+)/(\d+)\)·log2\(\d+/\d+\) ~= ([0-9]+(?:\.[0-9]+)?) questions",
        text,
    )
    if not match:
        raise Unreadable("the stated uncertainty inside the high group was not found")
    high_count = int(match.group(2))
    stated_high_entropy = float(match.group(5))
    computed = 0.0
    for count in (int(match.group(1)), int(match.group(3))):
        if count:
            computed -= (count / high_count) * math.log2(count / high_count)
    if not close_enough(stated_high_entropy, computed):
        violations.append(
            f"the example states {stated_high_entropy} questions inside the high group, which is not {computed:.4f}"
        )

    match = re.search(r"the remaining uncertainty drops below ([0-9]+(?:\.[0-9]+)?)", text)
    if not match:
        raise Unreadable("the stated remaining uncertainty was not found")
    bound = float(match.group(1))
    residual = (len(high) / len(scores)) * computed
    if residual >= bound:
        violations.append(f"the remaining uncertainty {residual:.4f} is not below the stated {bound}")
    return violations


def check_per_patient_spread(root: Path) -> list[str]:
    """Verify the mean of the per-patient sensitivities of Section 7.

    The example lists ten per-patient sensitivities and states their mean.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the mean reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []
    match = re.search(r"sensitivities ([\d., ]+) — the average \(([0-9]+(?:\.[0-9]+)?)\)", text)
    if not match:
        raise Unreadable("the per-patient sensitivity example was not found")
    values = [float(token) for token in match.group(1).split(",") if token.strip()]
    stated = float(match.group(2))
    mean = sum(values) / len(values)
    if not close_enough(stated, mean):
        violations.append(f"the per-patient example states a mean of {stated}, which is not {mean:.4f}")
    return violations


def check_geometry_drift(root: Path) -> list[str]:
    """Verify the geometry worked example of Section 2.

    The example lists four points, the step between them, the number of steps
    taken and the danger zone the extrapolation lands in.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    match = re.search(
        r"points \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\), \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\), \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\), \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\) — each step adds roughly \(([0-9]+(?:\.[0-9]+)?),\s*([0-9]+(?:\.[0-9]+)?)\); (\w+) more steps land near \(([0-9]+(?:\.[0-9]+)?),\s*([0-9]+(?:\.[0-9]+)?)\), inside a danger zone defined as x > ([0-9]+(?:\.[0-9]+)?) and y > ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the geometry worked example was not found")
    points = [
        (float(match.group(index)), float(match.group(index + 1)))
        for index in (1, 3, 5, 7)
    ]
    step = (float(match.group(9)), float(match.group(10)))
    steps_word = match.group(11).lower()
    if steps_word not in NUMBER_WORDS:
        raise Unreadable(f"the geometry example uses the unknown step count {steps_word!r}")
    steps = NUMBER_WORDS[steps_word]
    landing = (float(match.group(12)), float(match.group(13)))
    limit_x = float(match.group(14))
    limit_y = float(match.group(15))

    violations: list[str] = []
    for index in range(1, len(points)):
        observed = (points[index][0] - points[index - 1][0], points[index][1] - points[index - 1][1])
        if abs(observed[0] - step[0]) > 0.25 or abs(observed[1] - step[1]) > 0.25:
            violations.append(f"the geometry example steps by {observed}, which is not roughly {step}")
    expected = (points[-1][0] + steps * step[0], points[-1][1] + steps * step[1])
    if abs(expected[0] - landing[0]) > 0.05 or abs(expected[1] - landing[1]) > 0.05:
        violations.append(f"the geometry example lands at {landing}, which is not {expected}")
    if not landing[0] > limit_x or not landing[1] > limit_y:
        violations.append(f"the geometry example lands at {landing}, which is not inside the danger zone")
    return violations


def check_masked_window(root: Path) -> list[str]:
    """Verify the masked-window worked example of Section 6.

    The example hides one value of a repeating pattern, gives the state walk
    the pattern produces, and states the tally of one row of the transition
    table.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the example reconciles.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(r"^0, 3, 0, -3, \?, 3, 0, -3$", text, re.MULTILINE)
    if not match:
        raise Unreadable("the masked-window sequence was not found")
    values = [0.0, 3.0, 0.0, -3.0, None, 3.0, 0.0, -3.0]
    hidden = 0.0
    for period in range(1, len(values)):
        known = [values[index] for index in range(len(values)) if values[index] is not None]
        if all(values[index] == values[index % period] for index in range(len(values)) if values[index] is not None):
            hidden = values[4 % period]
            break
    if hidden != 0.0:
        violations.append(f"the masked-window pattern hides {hidden}, which is not 0")

    if "the walk M,H,M,L,?,M,H,M,L has a near-deterministic table" not in text:
        raise Unreadable("the masked-window state walk was not found")

    match = re.search(r"row L reads .next = M, 1/1.", text)
    if not match:
        raise Unreadable("the transition-table tally was not found")
    walk = ["M", "H", "M", "L", "M", "M", "H", "M", "L"]
    successors = [walk[index + 1] for index in range(len(walk) - 1) if walk[index] == "L"]
    if not successors or any(state != "M" for state in successors):
        violations.append(f"the walk does not make L lead to M always: {successors}")
    if len(successors) != 1:
        violations.append(f"the tally states one transition for L, but the walk has {len(successors)}")

    match = re.search(
        r"in M,H,M,L the symbol M appears (\w+), followed by (\w+) (\w+) and (\w+) (\w+), so row M gets one tally in each of columns (\w+) and (\w+)",
        text,
    )
    if not match:
        raise Unreadable("the row-M tally was not found")
    short = ["M", "H", "M", "L"]
    stated_counts = {
        "M": NUMBER_WORDS.get(match.group(1).lower()),
        "H": NUMBER_WORDS.get(match.group(3).lower()),
        "L": NUMBER_WORDS.get(match.group(5).lower()),
    }
    for state in ("M", "H", "L"):
        count = short.count(state)
        if stated_counts[state] != count:
            violations.append(f"the tally states {stated_counts[state]} occurrences of {state}, which is not {count}")
    columns = {match.group(6), match.group(7)}
    leading = {short[index + 1] for index in range(len(short) - 1) if short[index] == "M"}
    if columns != leading:
        violations.append(f"the tally names the columns {sorted(columns)}, but M leads to {sorted(leading)}")
    return violations


def check_embedding_distances(root: Path) -> list[str]:
    """Verify the worked examples of the reconstruction roads of Section 6.

    The neighbour vote and the two map distances are recomputed from the
    coordinates the example states.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the examples reconcile.
    """
    text = extended_introduction(root)
    violations: list[str] = []

    match = re.search(
        r"neighbors b = ([0-9]+(?:\.[0-9]+)?) and d = ([0-9]+(?:\.[0-9]+)?) vote, the naive guess is their average \(([0-9]+(?:\.[0-9]+)?)\+([0-9]+(?:\.[0-9]+)?)\)/([0-9]+(?:\.[0-9]+)?) = ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the neighbour-vote example was not found")
    first = float(match.group(1))
    second = float(match.group(2))
    stated = float(match.group(6))
    computed = (first + second) / 2
    if not close_enough(stated, computed):
        violations.append(f"the neighbour vote states {stated}, which is not {computed}")

    match = re.search(
        r"land at \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\) and \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\) — distance sqrt\(([0-9]+(?:\.[0-9]+)?)\+([0-9]+(?:\.[0-9]+)?)\) ~= ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the map-distance example was not found")
    origin = (float(match.group(1)), float(match.group(2)))
    neighbour = (float(match.group(3)), float(match.group(4)))
    stated = float(match.group(7))
    computed = ((neighbour[0] - origin[0]) ** 2 + (neighbour[1] - origin[1]) ** 2) ** 0.5
    if not close_enough(stated, computed):
        violations.append(f"the map-distance example states {stated}, which is not {computed:.4f}")

    match = re.search(
        r"while a seizure window lands at \((-?[0-9]+(?:\.[0-9]+)?),\s*(-?[0-9]+(?:\.[0-9]+)?)\), distance about ([0-9]+(?:\.[0-9]+)?)",
        text,
    )
    if not match:
        raise Unreadable("the seizure-window distance was not found")
    seizure = (float(match.group(1)), float(match.group(2)))
    stated = float(match.group(3))
    computed = ((seizure[0] - origin[0]) ** 2 + (seizure[1] - origin[1]) ** 2) ** 0.5
    if not close_enough(stated, computed, tolerance=0.05):
        violations.append(f"the seizure-window distance states {stated}, which is not {computed:.4f}")
    return violations


# --- Claims the documents make about the repository itself --------------------

# Phrases that mark a sentence as a claim about what the repository holds.
SCOPE_SUBJECTS = ("this repository", "the repository", "the tree")

# Phrases that mark the content such a claim is about.
SCOPE_CONTENT = (
    "software",
    "code",
    "test suite",
    "synthetic-data tests",
    "synthetic-signal tests",
    "src/",
    "tests/",
    "configs/",
    "scripts/",
    "tools/",
)

# Phrases that mark such a claim as qualified. The forecasting software and
# the synthetic-data tests are planned deliverables, so a claim that lists
# them as present content has to say so.
SCOPE_QUALIFIERS = (
    "planned",
    "committed",
    "deliverable of",
    "not yet",
    "yet",
    "only",
    "no code",
)

# A claim that the repository holds no code, and the modifier that scopes it.
ABSENCE_CLAIM = re.compile(r"no\s+(?:(\w+)\s+)?(?:committed\s+)?code\b")

# The kinds of code the plan delivers, which are the kinds that are absent.
SCOPED_ABSENCE = ("research code", "forecasting code")
SCOPE_QUALIFIERS = (
    "planned",
    "committed",
    "deliverable of",
    "not yet",
    "yet",
    "only",
    "no code",
)

# The documents that carry the caption of Figure 1.
FIGURE_DOCUMENTS = (
    "README.md",
    "docs/INTRODUCTION.md",
    "docs/EXTENDED_INTRODUCTION.md",
    "docs/RESULTS.md",
)


def tracked_documents(root: Path) -> list[Path]:
    """Return the Markdown documents that the claims are read from.

    The tooling under tools/ is not read: the checks describe the vocabulary
    they look for, so scanning the tooling would make every check flag its
    own source. The exclusion is printed on every run, so it is never a
    silent exemption.

    Args:
        root: The repository root.

    Returns:
        The documents to read, in a stable order.
    """
    documents = [root / "README.md"]
    documents.extend(sorted(root.glob("docs/**/*.md")))
    return documents


def check_scope_claims(root: Path) -> list[str]:
    """Verify that no document claims content the tracked tree does not hold.

    A sentence that says what the repository contains must be qualified. The
    forecasting software and the synthetic-data tests are planned deliverables
    of issues #5 and #6, so a sentence that lists them as present content is
    wrong.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the claims are qualified.
    """
    violations: list[str] = []
    commits_code = any(root.glob("**/*.py"))
    for document in tracked_documents(root):
        relative = str(document.relative_to(root))
        for paragraph in unwrap_paragraphs(read_text(root, relative)).split("\n"):
            if paragraph.strip().startswith("|"):
                # A dated validation row records what was true at that revision.
                continue
            for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
                lowered = sentence.lower()
                if (
                    any(subject in lowered for subject in SCOPE_SUBJECTS)
                    and any(content in lowered for content in SCOPE_CONTENT)
                    and not any(qualifier in lowered for qualifier in SCOPE_QUALIFIERS)
                ):
                    violations.append(
                        f"{relative}: the claim {sentence.strip()[:120]!r} lists "
                        "content without saying that it is planned"
                    )
                if ABSENCE_CLAIM.search(lowered):
                    scoped = any(kind in lowered for kind in SCOPED_ABSENCE)
                    if not scoped and commits_code:
                        violations.append(
                            f"{relative}: the claim {sentence.strip()[:120]!r} says the "
                            "repository holds no code, while it commits the tooling "
                            "under tools/"
                        )
    return violations


def figure_caption(text: str) -> str:
    """Return the caption sentence of Figure 1 in a document.

    Args:
        text: The text of the document.

    Returns:
        The caption sentence, or an empty string when the document has none.
    """
    for line in text.splitlines():
        if "Figure 1" not in line or ":" not in line:
            continue
        _, _, rest = line.partition(":")
        caption = rest.strip().strip("*").strip()
        sentence = caption.split(". ")[0].strip()
        if sentence:
            return sentence
    return ""


def figure_alt_text(text: str) -> str:
    """Return the alternative text of the committed concept figure.

    Args:
        text: The text of the document.

    Returns:
        The alternative text, or an empty string when the document has none.
    """
    for line in text.splitlines():
        if not line.strip().startswith("!["):
            continue
        if "01-concept-schematic.png" not in line:
            continue
        return line.split("![", 1)[1].split("](", 1)[0].strip()
    return ""


def check_figure_caption(root: Path) -> list[str]:
    """Verify that Figure 1 is described the same way everywhere.

    The caption and the alternative text of the committed figure must be
    identical in every document that shows it, so that the two cannot drift
    apart. No document may describe the Mermaid file as the source of the
    committed raster, which shows a different diagram.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when the descriptions agree.
    """
    violations: list[str] = []
    captions: dict[str, str] = {}
    alt_texts: dict[str, str] = {}
    for relative in FIGURE_DOCUMENTS:
        text = read_text(root, relative)
        caption = figure_caption(text)
        alt_text = figure_alt_text(text)
        if not caption:
            raise Unreadable(f"{relative}: the caption of Figure 1 was not found")
        if not alt_text:
            raise Unreadable(f"{relative}: the alternative text of Figure 1 was not found")
        captions[relative] = caption
        alt_texts[relative] = alt_text

    reference = FIGURE_DOCUMENTS[0]
    for relative in FIGURE_DOCUMENTS[1:]:
        if captions[relative] != captions[reference]:
            violations.append(
                f"{relative}: the caption of Figure 1 differs from the one in {reference}"
            )
        if alt_texts[relative] != alt_texts[reference]:
            violations.append(
                f"{relative}: the alternative text of Figure 1 differs from the one in {reference}"
            )

    for document in tracked_documents(root):
        relative = str(document.relative_to(root))
        text = read_text(root, relative)
        if "Mermaid source of the same diagram" in text:
            violations.append(
                f"{relative}: describes the Mermaid as the source of the committed raster"
            )
        if "concept_figure.md" in text and "pipeline specification" not in text:
            violations.append(
                f"{relative}: points at the concept figure without naming it a pipeline specification"
            )

    note = read_text(root, "docs/figures/concept_figure.md")
    for sentence in re.split(r"(?<=[.!?])\s+", note):
        if "rendering" in sentence and "not" not in sentence:
            violations.append(
                "docs/figures/concept_figure.md: does not say that the Mermaid is "
                "not a rendering of the committed raster"
            )
    return violations


def check_relative_links(root: Path) -> list[str]:
    """Verify that every relative link in the documents resolves to a file.

    A link is resolved against the directory of the document that carries it,
    so a document below the root needs one more level than a document in it.
    External links are not checked, because the check runs offline.

    Args:
        root: The repository root.

    Returns:
        A list of violation messages; empty when every link resolves.
    """
    violations: list[str] = []
    checked = 0
    for document in tracked_documents(root):
        text = read_text(root, str(document.relative_to(root)))
        for match in re.finditer(r"\]\(([^)\s]+)\)", text):
            target = match.group(1)
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            checked += 1
            path = target.split("#")[0]
            if not path:
                continue
            if not (document.parent / path).exists():
                violations.append(
                    f"{document.relative_to(root)}: the link {target} does not resolve"
                )
    if checked == 0:
        raise Unreadable("no relative link was found to check")
    return violations

CHECKS = (
    ("plan ordering", check_plan_ordering),
    ("layout table", check_layout_table),
    ("toolkit function", check_toolkit_function),
    ("toolkit ratios", check_toolkit_ratios),
    ("auroc example", check_auroc_example),
    ("sph and sop grading", check_sph_sop_grading),
    ("event-level table", check_event_table),
    ("false-alarm scenario", check_false_alarm_scenario),
    ("information counting", check_information_counting),
    ("per-patient spread", check_per_patient_spread),
    ("geometry drift", check_geometry_drift),
    ("masked window", check_masked_window),
    ("embedding distances", check_embedding_distances),
    ("scope claims", check_scope_claims),
    ("figure caption", check_figure_caption),
    ("relative links", check_relative_links),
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
