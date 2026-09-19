# EEG Seizure Forecasting (Paper 2)

This independent research repository plans and tracks seizure prediction/forecasting using the Paper 1 foundation encoder on the MLSPred-Bench benchmarks derived from TUSZ. It provides forecasting utilities for transparent review and extension.

## Series position

This is **Paper 2** of the clinical EEG foundation-model series (4 papers). **It builds on Paper 1** (`eeg-foundation-benchmark`), whose pretrained encoder and preprocessing pipeline are its inputs.

## Research plan

| Planned work | Expected outcome |
|---|---|
| Adapt Paper 1 encoder to forecasting heads (SPH/SOP protocol) | Forecasting models on frozen encoder. |
| Evaluate on MLSPred-Bench's 12 ML-ready TUSZ splits | Benchmark-comparable results. |
| Compare vs. window-level detection (Paper 1) and physics-informed baselines | Quantified forecasting gain. |
| Cross-patient generalization analysis | Leave-patient-out performance report. |

**Current status:** planning stage; blocked on Paper 1 encoder.

## What is included

| Path | Contents |
|---|---|
| `src/` | Forecasting heads, SPH/SOP evaluation utilities. |
| `tests/` | Synthetic signal tests. |
| `docs/` | Research status, methods scope, and contribution guidance. |

## Use and validation

```bash
python -m pytest -q
```

## Keywords

EEG, seizure forecasting, epilepsy, TUSZ, MLSPred-Bench, foundation models, reproducible research.

## Documentation

- [Introduction for new readers](docs/INTRODUCTION.md)
