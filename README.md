# EEG Seizure Forecasting

This independent research repository plans and tracks seizure prediction/forecasting using the frozen foundation encoder from the companion benchmark (`eeg-foundation-benchmark`) on the MLSPred-Bench benchmarks derived from TUSZ. It will provide forecasting utilities for transparent review and extension.

## Introduction

Clinical EEG interpretation is manual, expertise-limited, and slow. *Seizure forecasting* — warning minutes before onset within a defined seizure-prediction horizon (SPH) and seizure-occurrence period (SOP) — is clinically more consequential than detection, but early claims failed under statistically rigorous evaluation on continuous recordings (Mormann et al. 2007). This paper asks whether a foundation encoder pretrained self-supervised on TUEG (companion benchmark `eeg-foundation-benchmark`) improves seizure forecasting on TUSZ over window-level detectors and from-scratch baselines, under event-based SPH/SOP metrics, leave-patient-out evaluation, and false-alarm-rate reporting. Full background, research questions, data table, and references: [docs/INTRODUCTION.md](docs/INTRODUCTION.md).

## Extended introduction

The extended introduction develops the prior-work gap (window-level AUROC inflates apparent performance; leave-patient-out evaluation is inconsistent; false-alarm rate at fixed sensitivity is seldom reported), surveys foundation encoders (BIOT, EEGPT, LaBraM, BENDr, CBraMod), and motivates the frozen-encoder-first design: [docs/EXTENDED_INTRODUCTION.md](docs/EXTENDED_INTRODUCTION.md). Concept figures live in [docs/figures/](docs/figures/).

![Concept figure: a frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows](docs/figures/01-concept-schematic.png)

*Figure 1: A frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows. (Editable pipeline specification: [docs/figures/concept_figure.md](docs/figures/concept_figure.md).)*

## Materials and methods

Forecasting heads (temporal convolution; attention-based comparator) attach to the frozen companion encoder; full fine-tuning is reported as an upper bound. Evaluation is event-based, not window-based: a warning counts as correct only if a seizure begins within its SOP, false alarms are counted per hour on seizure-free continuous recordings, and latency is reported as a median/IQR distribution. All splits are subject-disjoint with leakage checks inherited from the companion benchmark; uncertainty is computed at the subject level (bootstrap-by-subject default; DeLong where appropriate; permutation for small n). Full protocol, the two open pre-registered decisions, the parametric/non-parametric decision guide, and the non-negotiable hygiene rules: [docs/METHODS.md](docs/METHODS.md).

The work is planned as 14 atomic, dependency-annotated issues (umbrellas #1–#4 with [XS]/[S] children):

| Issue | Task | Depends on |
|---|---|---|
| #5 [S] | Forecasting heads on frozen encoder interface | Companion encoder (external; synthetic signals first) |
| #6 [S] | SPH/SOP event-based metrics + synthetic tests | #5 |
| #4 [M] | Umbrella: heads + evaluation | #5, #6 |
| #11 [XS] | Pre-register SPH/SOP grid in `configs/` | #4 |
| #10 [S] | Run forecasting on 12 MLSPred-Bench splits | #11, #9 |
| #8 [S] | Comparison table vs detection/physics-informed baselines | #10 |
| #2 [L] | Umbrella: MLSPred-Bench evaluation | #4; children #11, #10, #8 |
| #9 [XS] | Pre-register patient-level failure-factor hypotheses | #4 |
| #7 [S] | Leave-patient-out analysis + hypothesis tests | #9 |
| #3 [M] | Umbrella: cross-patient generalization | #2; children #9, #7 |
| #12 [S] | Figure scripts for results package | #3 |
| #13 [XS] | Reproducibility re-run of tables/figures | #12 |
| #14 [XS] | Draft manuscript outline | #12 |
| #1 [L] | Umbrella: results package + manuscript | #3; children #12, #13, #14 |

Every pre-registration precedes the run it governs: the SPH/SOP grid (#11) and the failure-factor hypotheses (#9) are committed before the splits are run (#10), and the leave-patient-out hypotheses (#9) before that analysis (#7). A registration that follows the results it governs is not a registration (`docs/RESULTS.md` Table 1 and Table 6).

## Results

Paper-style results live in [docs/RESULTS.md](docs/RESULTS.md): a completed status table plus pre-registered captioned shell tables (event-based SPH/SOP performance across the 12 splits, sensitivity at fixed false-alarms/hour, baseline comparisons, leave-patient-out distribution, failure-factor hypothesis tests, latency distribution), each linked to the issue that authorizes filling it. **Current status: planning stage — no empirical results yet.** All real-data work is blocked on the Temple University DUA for TUEG/TUSZ and on the companion encoder artifact; per hygiene rule 4, every future table carries a data-provenance note (synthetic / eegmmidb / TUSZ-under-DUA).

## Repository layout

| Path | Contents | Status |
|---|---|---|
| `docs/` | Introduction, extended introduction, methods, results skeleton, concept figures | Committed |
| `tools/` | Repository consistency checks for the issue plan, the layout, the claims the documents make about themselves and the arithmetic of the worked examples | Committed |
| `src/` | Forecasting heads, SPH/SOP evaluation utilities | Planned — deliverable of issues #5/#6 |
| `tests/` | Synthetic signal tests | Planned — deliverable of issues #5/#6 |
| `configs/` | Pre-registered SPH/SOP grid | Planned — deliverable of issue #11 |

## Use and validation

No research code is committed yet: the forecasting utilities and their synthetic-signal tests are the planned deliverables of issues #5/#6, so there is no forecasting test suite to run. The repository does ship documentation checks, which read the documents and re-derive the claims they make:

```bash
python tools/check_docs.py
```

When issues #5/#6 land, validation is `python -m pytest -q` on synthetic signals (data-free). Real-data compute is deferred (needs environment/data — TUEG/TUSZ DUA plus the companion encoder).

## Keywords

EEG, seizure forecasting, epilepsy, TUSZ, MLSPred-Bench, foundation models, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
- [Extended introduction](docs/EXTENDED_INTRODUCTION.md)
- [Methods](docs/METHODS.md)
- [Results](docs/RESULTS.md)
