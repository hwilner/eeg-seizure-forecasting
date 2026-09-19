# Introduction — Paper 2: Seizure Forecasting with Foundation Encoders

**Series note:** This is **Paper 2 of 4** in the clinical EEG foundation-model series. **It builds directly on Paper 1** (`eeg-foundation-benchmark`): the pretrained encoder and preprocessing pipeline are frozen inputs; this paper adds forecasting heads and the SPH/SOP evaluation protocol. Papers 3–4 reuse Paper 1's encoder, not this paper's heads.

## Background

Seizure *detection* on TUSZ is well studied; seizure *forecasting* (predicting seizures minutes ahead, with defined seizure-prediction horizon SPH and seizure-occurrence period SOP) is the clinically meaningful and less saturated task. MLSPred-Bench (2025) provides 12 ML-ready TUSZ forecasting benchmarks, enabling comparable evaluation.

## Research questions

1. Does a foundation encoder improve forecasting over window-level detection models and physics-informed baselines?
2. How does forecasting performance degrade across patients (leave-patient-out)?
3. What false-alarm rates are achievable at clinically usable sensitivity?

## Data

| Resource | Scale | Access |
|---|---|---|
| MLSPred-Bench (TUSZ-derived) | 12 benchmarks, >150 GB | Open |
| Paper 1 encoder + pipeline | internal | This series |

## Methods

Forecasting heads on frozen encoder, SPH/SOP event-based metrics, leave-patient-out evaluation, baseline comparisons.

## Expected contributions

- A benchmark-comparable foundation-model forecasting study with honest cross-patient evaluation.

## Scope and boundary

Planning, software, and synthetic tests live here. Forecasting performance is research-grade; no clinical deployment claims.
