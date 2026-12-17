# Methods — Seizure Forecasting

**Audience:** new contributors. This file states what exists, what is planned, which decisions are still open (and how we will decide them), and the statistical hygiene rules that are not negotiable.

## Done

- Repository scaffolding: `docs/` (this file, `INTRODUCTION.md`, `EXTENDED_INTRODUCTION.md`, `RESULTS.md` — a pre-registered results skeleton with captioned shell tables) and `tools/` (repository consistency checks for the issue plan, the layout, the claims the documents make about themselves and the arithmetic of the worked examples; Python standard library only). **No research code is committed yet:** `src/` (forecasting heads, SPH/SOP evaluation utilities) and `tests/` (synthetic signal tests) are planned deliverables of issues [#5](https://github.com/hwilner/eeg-seizure-forecasting/issues/5) and [#6](https://github.com/hwilner/eeg-seizure-forecasting/issues/6).
- Open issue backlog defining the intended work: [#4 Implement forecasting heads and SPH/SOP evaluation](https://github.com/hwilner/eeg-seizure-forecasting/issues/4), [#3 Leave-patient-out generalization analysis](https://github.com/hwilner/eeg-seizure-forecasting/issues/3), [#2 Run MLSPred-Bench forecasting evaluation](https://github.com/hwilner/eeg-seizure-forecasting/issues/2), [#1 Assemble results package and manuscript outline](https://github.com/hwilner/eeg-seizure-forecasting/issues/1) — umbrellas with atomic [XS]/[S] children #5–#14 and explicit Blocked-by chains.
- Inherited from the companion benchmark (`eeg-foundation-benchmark`): the channel×time patch transformer encoder with MAE-style pretraining, the preprocessing/windowing pipeline, the linear-probe vs. fine-tune evaluation pattern, TUEG staging scripts, the subject-disjoint split harness, and the synthetic phase-coupling test (pretrained AUROC 0.97–1.00 vs. from-scratch 0.47–0.58), plus the small real eegmmidb demo.

## Intended

All real-data work is blocked on the Temple University data-use agreement (DUA) for TUEG/TUSZ; issues #2–#4 assume that access. Concretely, once unblocked:

1. Attach forecasting heads (temporal convolution; attention-based as comparator) to the frozen companion encoder; fine-tuned encoder as an upper bound (issue #4).
2. Evaluate on the 12 MLSPred-Bench TUSZ-derived forecasting splits with event-based SPH/SOP scoring (issue #2).
3. Leave-patient-out generalization analysis with per-patient variance reporting (issue #3).
4. Compare against window-level detection (companion benchmark) and from-scratch EEGNet-style baselines; assemble the results package (issue #1).

## Planned decisions and rationale

**Frozen encoder first, fine-tune as upper bound.** The companion benchmark's synthetic result shows pretrained features already carry the signal; linear/head-only probing is the cleanest measure of what pretraining bought, and fine-tuning is reported separately so "adaptation skill" and "representation quality" are never conflated.

**Event-based metrics are primary.** Sensitivity at fixed false-alarms/hour under explicit SPH/SOP rules, plus warning-to-onset latency. Window-level AUROC is reported only as a secondary diagnostic because it inflates performance by ignoring temporal structure (the core lesson of the Mormann review [14] in `INTRODUCTION.md`).

### Open decision 1: detection windows vs. true forecasting targets

- *Option A:* relabel existing seizure-detection windows, treating a fixed pre-onset margin as "preictal." Cheap; reuses the companion benchmark's data plumbing; but risks training a very-early detector rather than a forecaster.
- *Option B:* construct true forecasting targets from continuous recordings with an explicit SPH (transition zone excluded from labels) and SOP (the warning window). Methodologically correct; more engineering.
- **Rule:** if the chosen SPH margin is short enough that preictal windows overlap detectable early-ictal patterns in a manual review of 20 random seizures, we adopt Option B; otherwise A is acceptable for the first benchmark pass and B is the required follow-up. Default assumption is **B**, per the SPH/SOP definitions already fixed in MLSPred-Bench.

### Open decision 2: class-imbalance strategy

Seizures occupy a tiny fraction of recording hours. Options:

- *Resampling* (oversample preictal / undersample interictal): simple, but distorts the false-alarm-rate estimates unless correction is applied at evaluation time.
- *Focal loss:* down-weights easy negatives without touching the data distribution; harder to tune, interacts with calibration.
- *Threshold tuning only:* train plain, move the operating threshold to hit a target false-alarm rate; cleanest evaluation story, may underuse the model.
- **Rule:** start with threshold tuning on a plain weighted-BCE baseline (it keeps evaluation honest). Add focal loss only if sensitivity at ≤0.1 false alarms/hour is more than 5 points below the resampling variant on validation. Any resampling is applied to training folds only, never to validation/test folds.

## Parametric vs. non-parametric: the decision guide

EEG windows from the same patient are correlated — sometimes strongly. Treating them as independent data points is the single most common way EEG papers produce too-narrow confidence intervals and too-small p-values. **Rule zero: all uncertainty is computed at the subject level, never the window level.**

```mermaid
flowchart TD
    Q1{Comparing two models'<br/>AUROC on same patients?}
    Q1 -- yes --> Q2{DeLong assumptions plausible?<br/>large n, roughly elliptical scores}
    Q2 -- yes --> A1[DeLong test<br/>fast, standard]
    Q2 -- no / unsure --> A2[Bootstrap by SUBJECT:<br/>resample patients with replacement,<br/>recompute AUROC difference]
    Q1 -- no, small n or<br/>weird metric --> A3[Permutation test:<br/>shuffle patient-level labels,<br/>exact null distribution]
    A2 --> R[Report CI + p, n = #subjects]
    A3 --> R
    A1 --> R
```

Rules:

- **DeLong** for AUROC-vs-AUROC comparisons when the number of subjects per group is comfortably large and score distributions are not pathological; it is the literature standard and reviewers expect it.
- **Bootstrap by subject** (resample whole patients, with all their windows) whenever distributions look odd, sample sizes are modest, or the metric is anything other than AUROC (e.g., sensitivity at fixed false-alarms/hour, latency quantiles). This is our default for headline numbers.
- **Permutation** for small-n settings or when testing a null hypothesis of "no patient-level association" — exact and assumption-free.
- If DeLong and bootstrap-by-subject disagree materially, trust the bootstrap and report both.

## Hygiene rules (non-negotiable)

1. **Subject-wise splits.** No window, segment, or recording from a test patient may appear in training or validation, including in any pretraining-adjacent fine-tune. Leakage checks from the companion benchmark's harness run on every experiment.
2. **Pretraining hygiene.** The companion encoder was pretrained on TUEG; any patient used in downstream test sets must be flagged, and overlap between TUEG pretraining patients and TUSZ test patients is reported explicitly rather than assumed away.
3. **Calibration before deployment-shaped claims.** Forecasting probabilities are only interpretable after a calibration check on validation data; raw logits are never presented as "risk."
4. **Honest demo caveats.** The companion benchmark's strong numbers are a synthetic phase-coupling proof plus a small eegmmidb demo; they demonstrate the machinery works, not that real seizure forecasting works. Every results table must carry a note about data provenance (synthetic / eegmmidb / TUSZ-under-DUA).
5. **False alarms are reported per hour on continuous seizure-free recordings**, not per window — the unit a patient experiences.

## Definition of done for the paper

Issues #2–#4 closed with: event-based SPH/SOP results on all 12 MLSPred-Bench splits, leave-patient-out variance report, baseline comparisons under the identical harness, bootstrap-by-subject CIs on every headline number, and the results package from issue #1.

## Evaluation protocol detail

For contributors implementing issue #2, the scoring loop works as follows. The model reads a continuous recording and emits a risk score per time step. A warning is raised when the score crosses the operating threshold and persists for a minimum duration (to suppress single-sample flicker). After a warning, the system enters a refractory period equal to the SOP so that one seizure does not generate dozens of "separate" alarms. A warning counts as a **true** warning if an annotated seizure onset falls inside its SOP; otherwise it is one false alarm. False alarms are counted on seizure-free stretches and normalized **per hour**, and sensitivity is the fraction of annotated seizures preceded by a warning outside the SPH transition zone. The full curve — sensitivity as a function of false-alarms/hour, traced by sweeping the threshold — is the primary figure of the paper; single operating points are secondary.

Latency is measured from the moment the warning crosses threshold to the annotated electrographic onset, and reported as a distribution (median and interquartile range), never as a mean alone — latency distributions are heavy-tailed and means lie.

## Baselines and comparators

Every result table includes, under the identical harness and identical SPH/SOP scoring: (1) an EEGNet-style convolutional baseline trained from scratch [13]; (2) the companion benchmark's window-level detector repurposed with a pre-onset margin, to quantify how much of "forecasting" is just very early detection; (3) published foundation encoders (BIOT, EEGPT, LaBraM [6–8]) fine-tuned under our protocol; and (4) the frozen companion encoder with head-only training. Comparisons between (4) and the fine-tuned companion encoder bracket the value of adaptation. No baseline is tuned on test data; all hyperparameters are frozen from validation results before the test pass.

## Risks and how we handle them

- **Class imbalance is extreme.** Interictal hours outnumber preictal hours by orders of magnitude; this is why decision 2 above defaults to threshold tuning with honest evaluation rather than aggressive resampling.
- **Annotation ambiguity.** Seizure onset in scalp EEG has rater disagreement; we treat a tolerance of a few seconds around annotated onset as equivalent and report sensitivity to the choice.
- **Distribution shift within TUSZ.** TUSZ recordings come from routine care with varying montages and equipment; later work (`eeg-fairness-generalizability-audit`) audits this, and we pre-register the subgroup metadata fields it will need so our result files carry them from day one.
- **Negative results.** A finding that pretraining does *not* improve forecasting under event-based metrics is still a publishable, useful answer — the Mormann review's lesson [14] is that the field advances by honest nulls. The harness is built so a null result is as well-measured as a positive one.

## Contributor workflow notes

- **Config-first experiments.** Every run is described by a versioned config (encoder checkpoint, head type, SPH/SOP values, imbalance strategy, threshold-selection rule). No result enters the manuscript unless it regenerates from a committed config.
- **Test-set discipline.** The test pass runs once per model family, after all decisions on this page are frozen. If a bug forces a re-run, the re-run is logged with its reason in the results package.
- **Where new code goes.** Forecasting heads in `src/`; every head ships with a synthetic-signal test in `tests/` proving it can learn a planted pre-event pattern before it is allowed near real data — the same philosophy as the companion benchmark's phase-coupling proof. All code carries Google-style docstrings; the docstring check is part of the acceptance review for issues #5/#6.
- **Issue etiquette.** Decisions on this page that get resolved (e.g., decision 1 or 2) are recorded by editing this file in the same commit as the implementing code, and linked from the closing issue comment.
