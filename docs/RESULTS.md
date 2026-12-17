# Results — Seizure Forecasting

**Status: planning stage.** No empirical results exist yet in this repository. This file fixes the results structure *before* any data are touched: every table below is a pre-registered shell with its caption, columns, and the issue that authorizes filling it. Per the hygiene rules in `docs/METHODS.md`, every completed table will carry a data-provenance note (synthetic / eegmmidb / TUSZ-under-DUA), all uncertainty will be computed at the subject level, and false alarms will be reported per hour on continuous seizure-free recordings — never per window.

## Table 1. Repository status at a glance (completed)

*Table 1: Implementation and data-access status of each planned component as of 2026-11-19. "Blocked" refers to the Temple University DUA for TUEG/TUSZ and/or the companion encoder artifact.*

| Component | Artifact | Status | Tracking issue |
|---|---|---|---|
| Forecasting heads on frozen encoder | `src/` | Not started; synthetic-signal development allowed | #5 |
| SPH/SOP event-based metrics | `src/`, `tests/` | Not started; synthetic unit tests planned | #6 |
| Pre-registered SPH/SOP grid | `configs/` | Not started | #11 |
| MLSPred-Bench runs (12 splits) | `results/` | Blocked (DUA + encoder) | #10 |
| Baseline comparison table | `results/` | Blocked (DUA + encoder) | #8 |
| Leave-patient-out analysis | `results/` | Blocked (DUA + encoder) | #7 |
| Failure-factor hypotheses | `docs/ANALYSIS_PLAN.md` | Not started; must precede result inspection | #9 |
| Figure scripts | `figures/` or `src/figures/` | Not started | #12 |

## Pre-registered result tables (shells)

### Table 2. Event-based forecasting performance across the 12 MLSPred-Bench splits (shell — authorized by issues #11 → #10)

*Table 2: Event-based sensitivity at the pre-registered operating point for each MLSPred-Bench TUSZ-derived split, under the registered SPH/SOP grid. Warnings require threshold crossing with minimum persistence; one SOP refractory period per seizure. Sensitivity = fraction of annotated seizures preceded by a warning outside the SPH transition zone. Data provenance: TUSZ-under-DUA.*

| Split | SPH (min) | SOP (min) | Seizures (n) | Sensitivity | FA/hour | n subjects |
|---|---|---|---|---|---|---|
| 1–12 | — | — | — | — | — | — |

### Table 3. Sensitivity at fixed false-alarm rates (shell — authorized by issue #10)

*Table 3: Sensitivity at pre-registered false-alarm-rate operating points, pooled across splits with bootstrap-by-subject 95% CIs (n = #subjects). The full sensitivity-vs-FA/h curve is Figure 2; single operating points are secondary. Data provenance: TUSZ-under-DUA.*

| Model | Sens @ 0.06 FA/h | Sens @ 0.1 FA/h | Sens @ 0.25 FA/h | 95% CI (subject bootstrap) |
|---|---|---|---|---|
| Frozen companion encoder + head | — | — | — | — |
| Fine-tuned companion encoder (upper bound) | — | — | — | — |

### Table 4. Comparison vs detection and physics-informed baselines (shell — authorized by issue #8)

*Table 4: Forecasting models vs comparators under the identical harness and identical SPH/SOP scoring: (1) EEGNet-style from-scratch baseline; (2) companion window-level detector with pre-onset margin (quantifies very-early detection); (3) published foundation encoders (BIOT, EEGPT, LaBraM) fine-tuned under this protocol; (4) frozen companion encoder, head-only. Losses are reported as honestly as gains. Data provenance: TUSZ-under-DUA.*

| Model | Adaptation | Sens @ fixed FA/h | FA/h @ fixed sens | DeLong/bootstrap p vs (4) |
|---|---|---|---|---|
| EEGNet-style (from scratch) | full training | — | — | — |
| Companion detector + pre-onset margin | none | — | — | — |
| BIOT / EEGPT / LaBraM | fine-tuned | — | — | — |
| Companion encoder | frozen, head-only | — | — | reference |
| Companion encoder | fine-tuned | — | — | — |

### Table 5. Leave-patient-out per-patient performance distribution (shell — authorized by issue #7)

*Table 5: Per-patient forecasting performance under leave-patient-out evaluation — the full distribution, not means alone. Patient-level metadata fields (montage, seizure count, recording duration) are pre-registered so later work (`eeg-fairness-generalizability-audit`) can audit subgroups. Data provenance: TUSZ-under-DUA.*

| Held-out patient | Seizures (n) | Recording hours | Sensitivity | FA/hour | Notes |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

### Table 6. Patient-level failure-factor hypothesis tests (shell — authorized by issues #9 → #7)

*Table 6: Pre-registered failure-factor hypotheses (committed in `docs/ANALYSIS_PLAN.md` before any result inspection) tested against observed leave-patient-out failures. Each hypothesis is explicitly supported or rejected. Data provenance: TUSZ-under-DUA.*

| Hypothesis (from #9) | Test | Statistic | p / CI | Verdict |
|---|---|---|---|---|
| — | — | — | — | — |

### Table 7. Warning-to-onset latency distribution (shell — authorized by issue #10)

*Table 7: Latency from threshold crossing to annotated electrographic onset, reported as median and IQR (distributions are heavy-tailed; means are not reported alone). Sensitivity to a ±few-second onset-annotation tolerance is reported per the risk plan. Data provenance: TUSZ-under-DUA.*

| Model | Median latency (min) | IQR (min) | n warnings | Annotation-tolerance sensitivity |
|---|---|---|---|---|
| Frozen companion encoder + head | — | — | — | — |
| Fine-tuned companion encoder | — | — | — | — |

## Figures

*Figure 1 (committed): A frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows. Planning artifact, not data.* Source: [`figures/01-concept-schematic.png`](figures/01-concept-schematic.png); editable pipeline specification: [`figures/concept_figure.md`](figures/concept_figure.md).

![Concept figure: a frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows](figures/01-concept-schematic.png)

*Figure 2 (planned — issue #12, data from #10): Sensitivity as a function of false-alarms/hour on continuous seizure-free recordings, traced by sweeping the operating threshold. This is the primary figure of the paper; single operating points (Table 3) are secondary.*

*Figure 3 (planned — issue #12, data from #7): Leave-patient-out performance distribution with per-patient failure-factor annotations from Table 6.*

## Table 8. Validation record (completed)

*Table 8: Test and validation status per branch. This repository commits no research code yet, so there is nothing to run; the first test suite arrives with issues #5/#6 (synthetic, data-free). The repository's own documentation checks are recorded in the dated rows below. Real-data compute is deferred.*

| Branch | Commit | Command | Result | Date | Notes |
|---|---|---|---|---|---|
| main | ba4c3e8 | — | N/A — no code committed | 2026-11-19 | Docs-only restructure (README + this file); `pytest` becomes meaningful with issues #5/#6 |
| main | ea3d914 | `python tools/check_docs.py`; `python tools/check_guards.py` | 16 checks passed; 16 mutations applied and rejected | 2026-12-17 | Software verification of the documentation, repeated in a fresh clone of `origin`; CI run 49998417994 green on Python 3.10/3.11/3.12. Fills no pre-registered cell and produces no empirical result. See `docs/VERIFICATION.md`. |
| main | — | MLSPred-Bench runs | DEFERRED (needs environment/data — TUEG/TUSZ DUA + companion encoder) | — | Issues #2/#10; blocked chain #4→#2→#3→#1 |

## Negative and boundary results policy

A finding that TUEG pretraining does *not* improve forecasting under event-based metrics is a publishable, useful answer (the Mormann review's lesson). The harness is built so a null result is as well-measured as a positive one; nulls will be reported in these tables with the same CIs and provenance notes as positive results. The companion benchmark's strong synthetic phase-coupling numbers (pretrained AUROC 0.97–1.00 vs from-scratch 0.47–0.58) demonstrate the machinery works; they are not evidence that real seizure forecasting works, and no table here inherits them.
