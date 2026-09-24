# Introduction — Paper 2: Seizure Forecasting with Foundation Encoders

**Series note:** This is **Paper 2 of 4** in the clinical EEG foundation-model series. **It builds directly on Paper 1** (`eeg-foundation-benchmark`): the pretrained encoder and preprocessing pipeline are frozen inputs; this paper adds forecasting heads and the SPH/SOP evaluation protocol. Papers 3–4 reuse Paper 1's encoder, not this paper's heads.

**Concept figure:** the forecasting pipeline — continuous clinical EEG (TUSZ) → Paper 1 preprocessing → frozen TUEG-pretrained foundation encoder → forecasting head → warnings scored on an SPH/SOP timeline, with event-based evaluation (sensitivity at fixed false-alarms/hour, warning-to-onset latency, leave-patient-out splits). See [figures/concept_figure.md](figures/concept_figure.md) for a faithful Mermaid rendering (the FigForge/NeurIPS-style PNG could not be committed with the current text-only tooling).

## Background

Clinical EEG is the primary instrument for diagnosing and monitoring epilepsy, yet its interpretation is manual, expertise-limited, and slow [1, 2]. Two distinct machine-learning problems arise. *Seizure detection* identifies an ongoing seizure in continuous EEG; *seizure forecasting* (or prediction) aims to warn minutes before onset, within a defined seizure-prediction horizon (SPH) and seizure-occurrence period (SOP). Detection is comparatively mature: expert-annotated corpora such as the TUH EEG Seizure Corpus (TUSZ), a large subset of the Temple University Hospital EEG Corpus (TUEG, >60,000 clinical recordings [1]), have enabled strong convolutional and recurrent detectors [11, 13]. Forecasting is harder and clinically more consequential — even a few minutes of warning could allow patients to reach safety or trigger responsive intervention — but decades of work, summarized in the landmark review by Mormann and colleagues, showed that early prediction claims often failed on long continuous recordings with proper statistical controls [14].

Two developments make it timely to revisit forecasting. First, self-supervised foundation models now extract general-purpose EEG representations from large unlabeled corpora. The pretraining paradigm that transformed language modeling [5] has been adapted to EEG through contrastive learning (BENDr [9]), unified biosignal tokenization (BIOT [6]), vector-quantized masked modeling (LaBraM [8]), and masked spatio-temporal reconstruction (EEGPT [7], CBraMod [10]). These encoders learn regularities of ongoing brain dynamics from TUEG-scale data without labels — precisely the kind of slowly evolving, pre-ictal structure that supervised detectors, trained to recognize ictal patterns, may miss. Second, MLSPred-Bench-style benchmarking has standardized TUSZ-derived forecasting tasks into ML-ready segments with fixed SPH/SOP definitions, making honest, comparable evaluation possible for the first time. Together, these advances align with the field's broader shift toward statistically rigorous, ambulatory, and crowd-sourced forecasting evaluations [12].

This paper therefore asks whether a foundation encoder pretrained self-supervised on TUEG (Paper 1) improves seizure detection and forecasting on TUSZ relative to strong task-specific baselines, with explicit attention to the two failure modes that determine clinical usability: detection latency and false-alarm rate. Deep learning for EEG decoding is well established [2–4], but most models are trained from scratch per task and per patient; whether large-scale pretraining transfers to the pre-ictal regime remains an open question.

## Prior work and gap

Schirrmeister et al. established convolutional decoding of raw EEG [2]; EEGNet provided a compact, widely used baseline [13]; reviews by Craik et al. and Roy et al. catalogued both the progress and the reproducibility problems of EEG deep learning [3, 4]. On TUSZ specifically, detector development has been driven by the corpus authors and successors [11]. Foundation-model papers demonstrate transfer to seizure *detection* among other tasks [6–10], but three gaps remain: (1) forecasting under event-based SPH/SOP metrics is rarely evaluated — most studies report window-level AUROC, which inflates apparent performance and ignores temporal structure; (2) leave-patient-out evaluation, essential given inter-patient variability, is inconsistent; and (3) false-alarm rate at fixed sensitivity — the quantity clinicians actually care about — is seldom reported against continuous-recording baselines [12, 14].

## Research questions

1. Does a frozen or fine-tuned TUEG-pretrained foundation encoder improve seizure forecasting on TUSZ over window-level detectors and from-scratch deep baselines?
2. How does forecasting performance degrade under leave-patient-out evaluation, and how much variance is patient-specific?
3. What false-alarm rates (per hour) are achievable at clinically usable sensitivity, and what is the detection/forecasting latency distribution relative to annotated seizure onset?
4. Which pretraining objective (masked modeling vs. contrastive) and adaptation strategy (linear probe vs. fine-tune) yield the best sensitivity–false-alarm trade-off?

## Data

| Resource | Content | Scale | Access |
|---|---|---|---|
| Paper 1 encoder + pipeline | Frozen TUEG-pretrained representations | internal | This series |
| TUSZ [11] | Expert-annotated seizures on continuous clinical EEG | ~5,700 files, >3,000 seizures | Free academic license |
| MLSPred-Bench-style TUSZ forecasting segments | Fixed SPH/SOP task definitions and splits | 12 benchmarks | Derived from TUSZ under license |
| TUEG [1] | Unlabeled pretraining corpus (via Paper 1) | ~60,000+ recordings | Free academic license |

## Methods

Forecasting heads (temporal convolution and attention-based) are attached to the frozen Paper 1 encoder; full fine-tuning is compared as an upper bound. Preictal labels are constructed with pre-specified SPH (minutes before onset excluded as transition) and SOP (the warning window). Evaluation is event-based, not window-based: a warning counts as correct only if a seizure begins within the SOP, and false alarms are counted per hour on seizure-free continuous recordings [14]. Latency is measured from warning to electrographic onset. All splits are leave-patient-out, subject-disjoint, with patient-level leakage checks inherited from Paper 1's harness. Baselines include EEGNet-style convolutional detectors [13], TUSZ reference pipelines [11], and published foundation encoders (BIOT, EEGPT, LaBraM) evaluated under the identical protocol [6–8]. Sensitivity at fixed false-alarm rates, AUROC, and calibration of predicted risk are reported with bootstrap confidence intervals.

## Expected contributions

- The first foundation-model seizure *forecasting* study on TUSZ with event-based SPH/SOP metrics, latency analysis, and false-alarm-rate operating curves under leave-patient-out evaluation.
- A direct measurement of how much self-supervised TUEG pretraining buys over from-scratch training in the pre-ictal regime.
- Benchmark-comparable results that plug into the MLSPred-Bench-style harness established in Paper 1, enabling future models to be compared without re-running this study.

## Scope and boundary

This repository contains planning documents, software, and synthetic-data tests. Forecasting performance is research-grade; no clinical deployment or diagnostic claims are made. TUSZ/TUEG data are used strictly under the Temple University license and are never redistributed.

## References

[1] Obeid I, Picone J. The Temple University Hospital EEG Data Corpus. *Frontiers in Neuroscience* 10:196, 2016. doi:10.3389/fnins.2016.00196.

[2] Schirrmeister RT, Springenberg JT, Fiederer LDJ, Glasstetter M, Eggensperger K, Tangermann M, Hutter F, Burgard W, Ball T. Deep learning with convolutional neural networks for EEG decoding and visualization. *Human Brain Mapping* 38(11):5391–5420, 2017. doi:10.1002/hbm.23730.

[3] Craik A, He Y, Contreras-Vidal JL. Deep learning for electroencephalogram (EEG) classification tasks: a review. *Journal of Neural Engineering* 16(3):031001, 2019. doi:10.1088/1741-2552/ab0ab5.

[4] Roy Y, Banville H, Albuquerque I, Gramfort A, Falk TH, Faubert J. Deep learning-based electroencephalography analysis: a systematic review. *Journal of Neural Engineering* 16(5):051001, 2019. doi:10.1088/1741-2552/ab260c.

[5] Devlin J, Chang MW, Lee K, Toutanova K. BERT: Pre-training of deep bidirectional transformers for language understanding. *Proceedings of NAACL-HLT*, 2019. arXiv:1810.04805. doi:10.18653/v1/N19-1423.

[6] Yang C, Westover MB, Sun J. BIOT: Biosignal transformer for cross-data learning in the wild. *Advances in Neural Information Processing Systems* 36:78240–78260, 2023. arXiv:2305.10351.

[7] Wang G, Liu W, He Y, Xu C, Ma L, Li H. EEGPT: Pretrained transformer for universal and reliable representation of EEG signals. *Advances in Neural Information Processing Systems* 37:39249–39280, 2024.

[8] Jiang WB, Zhao LM, Lu BL. Large brain model for learning generic representations with tremendous EEG data in BCI (LaBraM). *International Conference on Learning Representations (ICLR)*, 2024. arXiv:2405.18765.

[9] Kostas D, Aroca-Ouellette S, Rudzicz F. BENDr: Using transformers and a contrastive self-supervised learning task to learn from massive amounts of EEG data. *Frontiers in Human Neuroscience* 15:653659, 2021. doi:10.3389/fnhum.2021.653659.

[10] Wang J, Zhao S, Luo Z, Zhou Y, Jiang H, Li S, Li T, Pan G. CBraMod: A criss-cross brain foundation model for EEG decoding. *International Conference on Learning Representations (ICLR)*, 2025. arXiv:2412.07236.

[11] Shah V, von Weltin E, Lopez S, McHugh JR, Veloso L, Golmohammadi M, Obeid I, Picone J. The Temple University Hospital Seizure Detection Corpus. *Frontiers in Neuroinformatics* 12:83, 2018. doi:10.3389/fninf.2018.00083.

[12] Kuhlmann L, Lehnertz K, Richardson MP, Schelter B, Zaveri HP. Seizure prediction — ready for a new era. *Nature Reviews Neurology* 14(10):618–630, 2018. doi:10.1038/s41582-018-0055-8.

[13] Lawhern VJ, Solon AJ, Waytowich NR, Gordon SM, Hung CP, Lance BJ. EEGNet: a compact convolutional neural network for EEG-based brain–computer interfaces. *Journal of Neural Engineering* 15(5):056013, 2018. doi:10.1088/1741-2552/aace8c.

[14] Mormann F, Andrzejak RG, Elger CE, Lehnertz K. Seizure prediction: the long and winding road. *Brain* 130(2):314–333, 2007. doi:10.1093/brain/awl241.