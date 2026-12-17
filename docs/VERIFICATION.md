# Verification Record

**Generated 2026-12-17 by executing this repository's own checks against the
tree at `main` @ `ea3d914`.** This record covers the repository's software
only. It reports no seizure-forecasting result, because none exists: the
real-data work is blocked on the Temple University data-use agreement for
TUEG/TUSZ and on the companion encoder artifact.

## What was executed

| Command | Outcome | Environment |
|---|---|---|
| `python tools/check_docs.py` | 16 checks passed | Python 3.11.2, Linux x86-64, standard library only |
| `python tools/check_guards.py` | 16 mutations applied, 16 rejected | Python 3.11.2, Linux x86-64 |
| CI run 49998417994 | success: checks on Python 3.10, 3.11 and 3.12, guards on Python 3.12 | GitHub Actions, `main` @ `ea3d914` |

The local runs were repeated in a fresh clone of `origin` at `ea3d914`, where
the same two commands gave the same outcomes. The checks read the tracked
Markdown and re-derive what it states:

| Check | What it re-derives |
|---|---|
| plan ordering | the issue plan read as a dependency graph: a pre-registration may not follow the results it governs |
| layout table | the README layout table against the tracked tree |
| toolkit function | the rule, the iteration and the fixed point of the toolkit |
| toolkit ratios | the sensitivity, the false-alarm rate and the AUROC |
| auroc example | the pairwise wins of the six-window score table |
| sph and sop grading | the grade of each of the three graded warnings |
| event-level table | the hits, the misses and the false alarms of the event-level example |
| false-alarm scenario | the two-system scenario and the counts the trade-off moves |
| information counting | the window set, the threshold and the uncertainty inside the high group |
| per-patient spread | the mean of the ten per-patient sensitivities |
| geometry drift | the points, the step and the danger zone |
| masked window | the hidden value and the tally of the transition table |
| embedding distances | the neighbour vote and the two map distances |
| scope claims | the claims the documents make about the repository itself |
| figure caption | the caption and the alternative text of Figure 1, in every document that shows it |
| relative links | every relative link, resolved against the document that carries it |

## What the sweep repaired

| Defect | Caught by |
|---|---|
| The failure-factor pre-registration (#9) was blocked by the evaluation run (#2), so it would have followed the results it governs | plan ordering |
| The mean of the ten per-patient sensitivities was stated as 0.59 | per-patient spread |
| The information-counting example counted nine windows its own table does not have, thresholded them at 0.5, and wrote the entropy of a 3:1 split as "(1/4)*2 = 0.81" | information counting |
| The false-alarm example converted 11 quiet hours of a ten-hour recording and moved the count "10 -> 22", an increase of twelve | false-alarm scenario |
| `docs/INTRODUCTION.md` claimed the repository contains software and synthetic-data tests | scope claims |
| `docs/RESULTS.md` captioned Figure 1 as a forecast head evaluated under SPH/SOP event-based scoring, which the figure does not show | figure caption |
| `docs/figures/concept_figure.md` called its Mermaid the source of the committed raster, which shows a different diagram; it is now named the editable pipeline specification | figure caption |
| The status sections of the README and the methods did not match the tracked tree | layout table, scope claims |

## What this does NOT establish

- **No seizure-forecasting result exists.** No TUSZ or TUEG data were accessed,
  no forecasting model was trained, and the pre-registered tables 2-7 of
  `docs/RESULTS.md` stay empty.
- **No number in the documentation is a measurement.** The checks recompute the
  arithmetic of the worked examples from the numbers those examples state.
  They do not verify that a worked example describes the real world.
- **The figures are not regenerated.** The raster figures are committed
  illustrations. The checks bind the caption and the alternative text to the
  documents that carry them, not to the pixels of the image.
- **External links are not checked.** The link check resolves relative links
  offline; the external links of the extended introduction are not fetched.
- **The issue plan is checked as a graph, not as a live schedule.** The check
  reads the README table. A card edited in GitHub without the table is not
  covered.
- **Coverage was not measured** and no statistical significance was assessed.

## Negative and unverified results

Recorded explicitly, so they are not mistaken for successes:

- The first CI run of the workflow this sweep added (49998417994) was green;
  there is no failed run to report.
- The mutation harness applied 16 mutations to a copy of the tree and every
  one of them was rejected. A mutation that applied to no rule would have
  counted as a pass, so the harness reports those separately.
- The checks cover the documents and the issue plan of this repository only.
  They say nothing about the companion benchmark, whose synthetic and public
  EEG results are the benchmark's own record.

## Reproducing

```bash
python tools/check_docs.py
python tools/check_guards.py
```