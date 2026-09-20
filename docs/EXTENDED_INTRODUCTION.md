# Extended Introduction — Paper 2: Seizure Forecasting

**Audience:** readers with no medical or machine-learning background.
**Builds on:** Paper 1 (`eeg-foundation-benchmark`). This paper reuses Paper 1's pretrained EEG encoder and preprocessing pipeline as frozen inputs and adds forecasting on top. All citations below are reused from `docs/INTRODUCTION.md` in this repository.

---

## 1. Epilepsy and seizures, in plain terms

Your brain runs on electricity. Billions of nerve cells (neurons) talk to each other with tiny electrical pulses, and those pulses can be picked up by sensors placed on the scalp. That recording is called an **EEG** (electroencephalogram) — literally "writing down the brain's electricity." An EEG looks like a set of wiggly lines, one line per sensor, changing over time.

**Epilepsy** is a common brain condition (about 1 in 26 people develop it in their lifetime) in which, every so often, a large group of neurons starts firing together in an abnormal, runaway rhythm. That event is a **seizure**. Depending on where and how widely it spreads, a seizure can look like a few seconds of staring blankly, uncontrolled shaking of the body, or a fall with loss of consciousness. Many seizures pass on their own, but they are dangerous when they happen at the wrong moment: while driving, swimming, crossing a street, or standing on stairs. For people whose seizures are not fully controlled by medication, the hardest part is often not the seizure itself but **never knowing when the next one will come**. That uncertainty restricts jobs, travel, independence, and peace of mind.

## 2. Detection vs. forecasting: reporting rain vs. the weather warning

There are two very different things a computer program could do with an EEG:

- **Detection** means noticing a seizure *while it is happening* (or just after it starts). This is like a weather report that tells you it is raining right now. Useful — a hospital monitor that detects seizures can call a nurse — but it does not give the patient any time to prepare.
- **Forecasting** (also called *prediction*) means warning *minutes before* a seizure starts. This is the weather warning: "heavy rain expected in the next 30 minutes — take an umbrella." A warning gives the patient time to sit down somewhere safe, stop driving, alert someone, or in some systems trigger an automatic treatment.

Forecasting is much harder than detection. During a seizure, the EEG shows obvious storm-like patterns that even simple algorithms can spot. *Before* a seizure, the brain often looks almost normal; the warning signs, if they exist, are subtle and slow-building. A landmark scientific review by Mormann and colleagues [14] — the "long and winding road" paper — showed that many early forecasting claims collapsed when tested honestly on long, continuous recordings with proper statistics. So the field learned to be skeptical, and any modern forecasting study must prove itself under strict conditions.

Here is the hopeful news. A few years ago, the same "learn first from huge amounts of unlabeled data, then specialize" recipe that transformed language AI (the idea behind BERT [5]) was applied to brain signals. Paper 1 of this series trained a **foundation model** on the Temple University Hospital EEG Corpus (TUEG) — more than 60,000 real hospital EEG recordings [1] — by having it learn the general "grammar" of brain activity without being told what any pattern means. Think of it as a student who has listened to 60,000 hours of brain music and developed an intuition for how it normally flows. In Paper 1's synthetic proof, this pretrained encoder separated signal classes with near-perfect accuracy (AUROC 0.97–1.00) while a model trained from scratch on the same small labeled data scored near chance (0.47–0.58). If pre-seizure EEG contains faint "changes in the weather," a model with that deep intuition is our best shot at noticing them. Paper 2 tests exactly that.

## 3. Why false alarms and latency decide everything

A forecasting system is judged in a hospital or a patient's home, not on a leaderboard. Two numbers dominate:

**False alarms.** Imagine a watch that warns you of a seizure 20 times a day when only one warning is real. Within a week you would turn it off — and then it helps nobody, including during the real seizure. Alarm fatigue is the single biggest reason seizure-warning devices fail in practice. So we do not just ask "how many seizures did it catch?" We ask: **at a level of sensitivity where real seizures are caught, how many false alarms per hour does the patient have to live with?**

**Latency and the warning window.** A warning that arrives 2 seconds before the seizure is useless; the patient cannot even sit down. A warning "sometime today" is equally useless. Useful forecasting lives in between: the warning must come early enough to act (the **seizure-prediction horizon**, SPH) and the seizure must actually arrive within a bounded window after the warning (the **seizure-occurrence period**, SOP), or the warning counts as false. We evaluate warnings *as events* under these SPH/SOP rules, not as abstract scores on isolated snippets of EEG — snippet-level scoring looks impressive but ignores time, and the Mormann review [14] showed it misleads.

## 4. The data

We plan to work with the **TUH EEG Seizure Corpus (TUSZ)** [11], a large collection of expert-annotated seizures on real hospital EEG (roughly 5,700 files, over 3,000 seizures), packaged into ready-to-use forecasting benchmarks in the MLSPred-Bench style (12 standardized task splits with fixed SPH/SOP definitions). Access to the underlying TUEG/TUSZ data requires the Temple University data-use agreement, so real-data experiments wait on that paperwork; everything in this repository is built so it can run the moment access is granted.

## 5. The two numbers that matter, as formulas

**Sensitivity at a fixed false-alarm rate.**
$$\text{Sensitivity} = \frac{\text{seizures with a warning in time}}{\text{all seizures}}$$
*Plain sentence:* out of every 100 real seizures, what fraction did the system warn for — and we only compare models at the same number of false alarms per hour, because any model can catch everything by alarming constantly.
(Background on the trade-off: [StatQuest — ROC and AUC](https://www.youtube.com/watch?v=4jRBRDbJemM).)

**Latency.**
$$\text{Latency} = t_{\text{seizure onset}} - t_{\text{warning}}$$
*Plain sentence:* how many minutes of warning time the patient actually gets between the alarm and the seizure starting — the quantity that decides whether they can get to safety.

## 6. Diagrams

**The concept — what a warning buys you:**

```mermaid
timeline
    title One patient's evening
    19:00 : EEG streams normally : Model quiet
    19:32 : Model issues warning (SPH reached)
    19:35 : Patient sits down, texts caregiver
    19:47 : Seizure begins (within SOP) : Patient already safe
```

**The planned pipeline:**

```mermaid
flowchart LR
    A[Raw EEG, 20+ scalp sensors] --> B[Preprocessing & windowing<br/>inherited from Paper 1]
    B --> C[Frozen Paper 1 foundation encoder<br/>pretrained on 60k+ TUEG recordings]
    C --> D[Forecasting head<br/>temporal conv / attention]
    D --> E{Event-based SPH/SOP scoring}
    E --> F[Sensitivity at fixed false-alarms/hour]
    E --> G[Warning-to-onset latency]
    E --> H[Leave-patient-out robustness]
```

**Where this paper sits in the series:**

```mermaid
flowchart TB
    P1[eeg-foundation-benchmark<br/>Paper 1: pretrained encoder,<br/>synthetic proof AUROC 0.97-1.00] --> P2[eeg-seizure-forecasting<br/>Paper 2: THIS REPO]
    P1 --> P3[eeg-clinical-risk-detection<br/>Paper 3: triage & risk, calibration]
    P1 --> P4[eeg-fairness-generalizability-audit<br/>Paper 4: fairness & shift audit]
    P2 -.audit subject.-> P4
    P3 -.audit subject.-> P4
```

## 7. Honest scope

Nothing here is a medical device, and no forecasting performance on real data exists yet in this repository — Paper 1's strong numbers come from a deliberately synthetic proof and a small real-data demo (eegmmidb), while the TUSZ forecasting experiments are blocked on the Temple University data-use agreement. This document explains the plan; `docs/METHODS.md` explains how we will keep it honest.

## References

Citations [1], [5], [11], [14] are reused verbatim from `docs/INTRODUCTION.md` in this repository (Obeid & Picone 2016, TUEG; Devlin et al. 2019, BERT; Shah et al. 2018, TUSZ; Mormann et al. 2007, seizure prediction review). No new citations are introduced here.

## 8. How the model actually "sees" a brain recording

A raw EEG is dozens of wiggly lines sampled hundreds of times per second — far too much for a computer to reason about directly. Paper 1's encoder handles this the way modern AI handles images: it chops the recording into small **patches** (short snippets of a few sensor channels at a time), converts each patch into a compact numerical summary, and lets a **transformer** — the same family of architecture behind modern language models — learn how patches relate to each other across channels and across time.

The clever part is how it learned without labels, because labels (expert markings of seizures) are rare and expensive while unlabeled EEG is abundant. During pretraining, the model plays a game: parts of the recording are hidden ("masked"), and the model must reconstruct what was hidden from the surrounding context. To succeed, it is forced to learn what normal brain activity looks like — its rhythms, its spatial patterns across the scalp, its slow drifts — across more than 60,000 hospital recordings. This is called **masked autoencoding (MAE-style) pretraining**, and it is why the encoder arrives at the forecasting task already fluent in the general grammar of brain signals. Paper 1's synthetic experiment showed the difference this makes: with pretraining, the encoder separated subtly different signal classes almost perfectly (AUROC 0.97–1.00); without it, the same architecture trained only on the small labeled data scored barely above a coin flip (0.47–0.58).

## 9. What success would look like — and what it would not

Success is not a single high score. A successful Paper 2 result has three parts: (1) the system catches a clinically meaningful fraction of seizures (say, sensitivity above 80%) at a false-alarm rate a person could actually live with (on the order of a few per day, not per hour); (2) warnings arrive with enough latency to act — minutes, not seconds; and (3) both properties survive leave-patient-out testing, meaning they hold for patients the model has never seen, not just familiar ones.

Equally important is what even a perfect result would *not* mean. It would not mean the device is ready for patients — that requires prospective trials, regulatory review, and evidence that warnings change outcomes. It would not mean forecasting works for every epilepsy type; focal and generalized seizures may behave very differently. And it would not diminish the honest history of this field: the Mormann review [14] taught us that impressive early results often dissolve under rigorous testing, which is exactly why this paper's evaluation rules are strict by design. Skepticism is not the enemy of this research; it is the method.

## 10. A note for readers who live with epilepsy

If you or someone you love has epilepsy, the honest summary is this: reliable seizure forecasting does not exist yet as a proven clinical tool, and this repository will not change that by itself. What it aims to do is answer a narrower scientific question — whether the new generation of self-supervised foundation models moves forecasting closer to feasibility — with evaluation honest enough that the answer, whatever it is, can be trusted. Research that overpromises has burned this community before [14]; this series would rather be modest and right.
