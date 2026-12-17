#!/usr/bin/env python3
"""Prove that the repository checks can fail.

Each mutation below breaks one rule that the documentation states. The
harness copies the tree, applies a mutation, runs the checks and requires a
rejection. A check that cannot fail is worse than no check, because it looks
like coverage.

Usage:
    python tools/check_guards.py

Exit codes:
    0  every mutation was rejected
    1  at least one mutation was applied but not rejected
    2  the harness could not run, so it proves nothing
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Each entry names the check that must reject the mutation, the file it is
# applied to, the text it replaces and the text it replaces it with.
MUTATIONS = (
    (
        "plan ordering",
        "README.md",
        "| #10 [S] | Run forecasting on 12 MLSPred-Bench splits | #11, #9 |",
        "| #10 [S] | Run forecasting on 12 MLSPred-Bench splits | #11 |",
    ),
    (
        "layout table",
        "README.md",
        "| `tools/` | Repository consistency checks for the issue plan, the layout, the claims the documents make about themselves and the arithmetic of the worked examples | Committed |",
        "| `tools/` | Repository consistency checks for the issue plan, the layout, the claims the documents make about themselves and the arithmetic of the worked examples | Planned — deliverable of issue #17 |",
    ),
    (
        "toolkit function",
        "docs/EXTENDED_INTRODUCTION.md",
        "f(3) = 1.5",
        "f(3) = 1.4",
    ),
    (
        "toolkit ratios",
        "docs/EXTENDED_INTRODUCTION.md",
        "sensitivity $`= 0.8`$",
        "sensitivity $`= 0.9`$",
    ),
    (
        "auroc example",
        "docs/EXTENDED_INTRODUCTION.md",
        "the P wins 8 of them",
        "the P wins 9 of them",
    ),
    (
        "sph and sop grading",
        "docs/EXTENDED_INTRODUCTION.md",
        "-> inside SPH no-man's land -> TOO LATE, doesn't count",
        "-> inside SPH no-man's land -> CORRECT FORECAST",
    ),
    (
        "event-level table",
        "docs/EXTENDED_INTRODUCTION.md",
        "80%, false-alarm rate 6/100 = 0.06/hour",
        "85%, false-alarm rate 6/100 = 0.06/hour",
    ),
    (
        "false-alarm scenario",
        "docs/EXTENDED_INTRODUCTION.md",
        "alarms 10 → 20.",
        "alarms 10 → 22.",
    ),
    (
        "information counting",
        "docs/EXTENDED_INTRODUCTION.md",
        "thresholding at 0.30",
        "thresholding at 0.50",
    ),
    (
        "per-patient spread",
        "docs/EXTENDED_INTRODUCTION.md",
        "average (0.58) hides",
        "average (0.59) hides",
    ),
    (
        "geometry drift",
        "docs/EXTENDED_INTRODUCTION.md",
        "land near (4.1,4.5)",
        "land near (3.1,3.5)",
    ),
    (
        "masked window",
        "docs/EXTENDED_INTRODUCTION.md",
        "the symbol M appears twice",
        "the symbol M appears once",
    ),
    (
        "embedding distances",
        "docs/EXTENDED_INTRODUCTION.md",
        "about 4.2; downstream",
        "about 3.2; downstream",
    ),
    (
        "scope claims",
        "docs/INTRODUCTION.md",
        "This repository currently contains planning documents and repository checks only; "
        "the forecasting software and the synthetic-data tests are the planned deliverables "
        "of issues #5 and #6.",
        "This repository contains planning documents, software, and synthetic-data tests.",
    ),
    (
        "figure caption",
        "docs/RESULTS.md",
        "Figure 1 (committed): A frozen EEG encoder",
        "Figure 1 (committed): A frozen transformer",
    ),
    (
        "relative links",
        "README.md",
        "(docs/figures/concept_figure.md)",
        "(docs/figures/concept_figure.mdx)",
    ),)


def copy_tree(source: Path, destination: Path) -> None:
    """Copy the repository tree, without its git history, into a directory.

    Args:
        source: The repository root to copy.
        destination: The directory to copy the tree into.
    """
    for entry in source.iterdir():
        if entry.name == ".git":
            continue
        target = destination / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target)
        else:
            shutil.copy2(entry, target)


def run_checks(tree: Path) -> tuple[int, str]:
    """Run the repository checks against a copy of the tree.

    Args:
        tree: The root of the copy to check.

    Returns:
        A tuple of the exit status of the checker and its output.
    """
    completed = subprocess.run(
        [sys.executable, str(tree / "tools" / "check_docs.py"), "--root", str(tree)],
        capture_output=True,
        text=True,
    )
    return completed.returncode, completed.stdout + completed.stderr


def main(argv: list[str] | None = None) -> int:
    """Apply every mutation and require the checks to reject it.

    Args:
        argv: The command line arguments, or None to read them from the
            process.

    Returns:
        0 when every mutation was rejected, 1 when a mutation slipped through,
        and 2 when the harness could not run.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="The repository root to mutate; defaults to the checkout holding this file.",
    )
    arguments = parser.parse_args(argv)
    root = arguments.root.resolve()

    with tempfile.TemporaryDirectory() as temporary:
        tree = Path(temporary) / "tree"
        tree.mkdir()
        copy_tree(root, tree)

        status, output = run_checks(tree)
        if status != 0:
            print("the clean tree does not pass the checks, so no mutation would prove anything")
            print(output)
            return 2

        caught = 0
        for name, relative_path, old, new in MUTATIONS:
            target = tree / relative_path
            text = target.read_text(encoding="utf-8")
            if old not in text:
                print(
                    f"FAIL {name}: the mutation does not apply, {relative_path} no longer "
                    f"contains {old!r}"
                )
                continue
            target.write_text(text.replace(old, new, 1), encoding="utf-8")
            status, output = run_checks(tree)
            target.write_text(text, encoding="utf-8")
            if status == 0:
                print(f"FAIL {name}: the checks still pass after the mutation")
            else:
                caught += 1
                print(f"PASS {name}: the checks rejected the mutation")

        print(f"{len(MUTATIONS)} mutations applied, {caught} rejected")
        if caught != len(MUTATIONS):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())