# Extended Introduction — Paper 2: Seizure Forecasting, From Tiny Examples Up

**Audience:** readers with no medical or machine-learning background.
Every technical term is first built on a tiny concrete example, then named.
**Builds on:** Paper 1 (`eeg-foundation-benchmark`); this repo reuses Paper 1's
pretrained encoder and adds forecasting on top. Citations refer to
[INTRODUCTION.md](INTRODUCTION.md) in this repository.

**Concept figure:** the forecasting pipeline — continuous EEG → Paper 1
preprocessing → frozen foundation encoder → forecasting head → warnings scored
on an SPH/SOP timeline — rendered in Mermaid at
[figures/concept_figure.md](figures/concept_figure.md).

---

## 1. A signal is just a list of numbers

Start tiny. Here is a complete brain-wave stand-in, eight numbers:

```
time:   1   2   3   4   5   6   7   8
value:  0   3   0  -3   0   3   0  -3
```

Connect the dots: up, down, up, down — a wiggle. An **EEG**
(electroencephalogram) is exactly this, one wiggly list per sensor on the
scalp, sampled hundreds of times per second. The pattern above repeats every
4 steps; if the 8 steps span one second, it wiggles twice per second — a
"2 Hz" rhythm, where **frequency** is just a fancy word for *repeats per
second*. Brains produce characteristic rhythms: slow swells in deep sleep,
medium "alpha" ripples in relaxed wakefulness, fast chatter in concentration.

**Epilepsy** is a common condition (about 1 in 26 people develop it) in which,
every so often, a large group of neurons starts firing together in a runaway
rhythm — a **seizure**. On the wiggly lines, a seizure looks like rhythmic
spikes that grow, evolve, and spread — an electrical storm interrupting the
weather. Many seizures pass on their own, but they are dangerous at the wrong
moment: driving, swimming, stairs. For people whose seizures aren't controlled
by medication, the hardest part is often **never knowing when the next one
will come**.

## 2. Detection vs. forecasting: rain report vs. weather warning

Two different jobs:

- **Detection**: notice a seizure *while it happens*. A hospital monitor that
  does this can call a nurse. But the patient gets no time to prepare.
- **Forecasting**: warn *minutes before*. Like "heavy rain in the next 30
  minutes — take an umbrella": time to sit down, stop driving, alert someone.

Forecasting is far harder. During a seizure, the storm is obvious. *Before* it,
the brain often looks almost normal; any warning signs are subtle and
slow-building. The landmark Mormann review [14] — "the long and winding road"
— showed many early forecasting claims collapsed under honest testing on long
continuous recordings. The field learned skepticism; this paper's strict rules
are the direct descendant of that lesson.

## 3. What counts as a correct warning? A clock-face example

Suppose a system must warn about a seizure that begins at **19:47**. We fix
two rules in advance:

- **SOP (seizure-occurrence period)** = 30 minutes: after a warning, the
  seizure must begin within 30 minutes, or the warning is a false alarm.
- **SPH (seizure-prediction horizon)** = 10 minutes: the 10 minutes right
  before onset are a no-man's land — a warning then arrives too late to act
  on and doesn't count as a successful forecast.

Now grade three warnings:

```
Warning at 19:15  -> seizure at 19:47 is 32 min later -> too early (outside SOP) -> FALSE ALARM
Warning at 19:20  -> 27 min later -> inside SOP, before SPH -> CORRECT FORECAST
Warning at 19:42  -> 5 min later -> inside SPH no-man's land -> TOO LATE, doesn't count
```

That is the entire SPH/SOP formalism: a warning window with a buffer in front
of it. **Latency** is just the minutes between warning and onset (here, 27 for
the good warning) — the time the patient actually gets to reach safety.

```mermaid
timeline
    title One patient's evening (SOP = 30 min, SPH = 10 min)
    19:00 : EEG streams normally : Model quiet
    19:20 : Warning issued : inside SOP, before SPH : correct forecast
    19:25 : Patient sits down, texts caregiver
    19:47 : Seizure begins : patient already safe
```

## 4. Why false alarms decide everything

Imagine a watch that warns 20 times a day when one warning is real. Within a
week you turn it off — and then it helps nobody. So the headline number is
never "how many seizures did it catch" alone. Any system can catch 100% by
alarming constantly. A tiny example: two systems watch the same 10 hours
containing 4 seizures.

```
System A: 3 of 4 seizures warned in time, 1 false alarm per hour
System B: 4 of 4 seizures warned,        12 false alarms per hour
```

B "wins" on sensitivity (100% vs 75%) and is clinically useless. Honest
reporting pairs every sensitivity with its **false-alarms-per-hour**, and
compares systems only at equal false-alarm rates. Alarm fatigue, not accuracy,
is the main reason seizure-warning devices fail in practice.

## 5. Scoring with pairs: AUROC from six windows

A model gives each 30-second EEG window a "pre-seizure risk" score:

```
score:  .05  .15  .35  .60  .75  .90
truth:    C    C    P    C    P    P     (P = truly pre-seizure, C = calm)
```

Pick one P and one C at random; what are the odds the P scored higher?
3 P's × 3 C's = 9 pairs; the P wins 8 of them (only the .35 P loses to the
.60 C). So the model ranks correctly ~89% of the time. That single number is
the **AUROC**: the probability a random positive outranks a random negative
— 0.5 is coin-flip, 1.0 is perfect. It summarizes ranking at every threshold
at once. Caveat: on continuous recordings, window-level AUROC can look great
while event-level SPH/SOP performance is poor [14] — which is why Section 3's
event rules, not AUROC, are this paper's primary scoreboard.

## 6. How the encoder learned without teachers: fill in the blank

Labels (expert-marked seizures) are rare; unlabeled EEG is abundant. Paper 1
exploited this with a game you can play on our toy wiggle. Hide one number:

```
0, 3, 0, -3, ?, 3, 0, -3
```

You can guess the `?` is 0 — you noticed the pattern. **Hiding a piece and
learning to fill it in forces understanding of the pattern's structure**, and
the hidden piece is its own answer key: no teacher required. Scaled up, the
encoder sees 2-second EEG windows with ~40% of channels hidden and must
reconstruct them, across 60,000+ hospital recordings [1]. To succeed it must
learn the grammar of brain activity — rhythms, spatial patterns, slow drifts.
This is **self-supervised pretraining** (masked autoencoding), the same
"learn first from huge unlabeled data, then specialize" recipe behind BERT [5].
Paper 1's synthetic proof showed the payoff: with pretraining, near-perfect
separation of subtle signal classes (AUROC 0.97–1.00); without it, the same
architecture on small labeled data scored near chance (0.47–0.58). If
pre-seizure EEG holds faint "changes in the weather," a model with that deep
intuition is our best shot at noticing them. Paper 2 tests exactly that.

## 7. The planned pipeline

```mermaid
flowchart LR
    A["Raw EEG, 20+ scalp sensors"] --> B["Preprocessing & windowing<br/>inherited from Paper 1"]
    B --> C["Frozen Paper 1 foundation encoder<br/>pretrained on 60k+ TUEG recordings"]
    C --> D["Forecasting head<br/>temporal conv / attention"]
    D --> E{"Event-based SPH/SOP scoring"}
    E --> F["Sensitivity at fixed false-alarms/hour"]
    E --> G["Warning-to-onset latency"]
    E --> H["Leave-patient-out robustness"]
```

The **forecasting head** is a small new module that reads the encoder's
summaries of recent minutes and outputs a warning score; the encoder itself
stays frozen, so this paper cleanly measures what pretraining bought.
**Leave-patient-out** testing means the patients we score on were never seen
during training — brains differ enough that "works on familiar patients"
proves little.

## 8. The data

We plan to work with the **TUH EEG Seizure Corpus (TUSZ)** [11]: roughly
5,700 files, over 3,000 expert-annotated seizures on real hospital EEG,
packaged into MLSPred-Bench-style forecasting benchmarks (12 standardized
task splits with fixed SPH/SOP definitions). Access requires the Temple
University data-use agreement, so real-data experiments wait on that
paperwork; the repository is built to run the moment access is granted.

## 9. Where this paper sits in the series

```mermaid
flowchart TB
    P1["eeg-foundation-benchmark<br/>Paper 1: pretrained encoder,<br/>synthetic proof AUROC 0.97-1.00"] --> P2["eeg-seizure-forecasting<br/>Paper 2: THIS REPO"]
    P1 --> P3["eeg-clinical-risk-detection<br/>Paper 3: triage & risk, calibration"]
    P1 --> P4["eeg-fairness-generalizability-audit<br/>Paper 4: fairness & shift audit"]
    P2 -.audit subject.-> P4
    P3 -.audit subject.-> P4
```

## 10. What success would look like — and what it would not

Success is three-part: (1) catch a clinically meaningful fraction of seizures
(say, sensitivity above 80%) at a false-alarm rate a person could live with
(a few per day, not per hour); (2) warnings arrive minutes, not seconds,
early; (3) both survive leave-patient-out testing.

Even a perfect result would *not* mean a device is ready for patients — that
requires prospective trials and regulatory review — nor that forecasting works
for every epilepsy type, nor that this field's history should be forgotten:
impressive early results often dissolved under rigorous testing [14], which is
why these evaluation rules are strict by design. Skepticism is not the enemy
of this research; it is the method.

## 11. Honest scope, and a note for readers who live with epilepsy

Nothing here is a medical device, and no real-data forecasting performance
exists yet in this repository — Paper 1's strong numbers come from a synthetic
proof and a small public-data demo (eegmmidb); TUSZ experiments are blocked on
the data-use agreement. Reliable seizure forecasting does not yet exist as a
proven clinical tool, and this repository will not change that by itself. It
aims to answer a narrower question — whether self-supervised foundation models
move forecasting closer to feasibility — with evaluation honest enough that
the answer, whatever it is, can be trusted [14].

## References

Citations [1], [5], [11], [14] are reused verbatim from
[INTRODUCTION.md](INTRODUCTION.md) in this repository (Obeid & Picone 2016,
TUEG; Devlin et al. 2019, BERT; Shah et al. 2018, TUSZ; Mormann et al. 2007,
seizure-prediction review).
