# Extended Introduction — Paper 2: Seizure Forecasting, From Tiny Examples Up

**Audience:** readers with no medical or machine-learning background.
Every technical term is first built on a tiny concrete example, then named.
**Builds on:** Paper 1 (`eeg-foundation-benchmark`); this repo reuses Paper 1's
pretrained encoder and adds forecasting on top. Citations refer to
[INTRODUCTION.md](INTRODUCTION.md) in this repository.

**New in this version:** each core concept now comes with **several
independent mathematical doors** — transition tables, counting-based
information theory, geometry, discrete iterated maps, frequency-count
probability — none requiring calculus. Choose whichever matches how you
think; they converge on the same idea.

![Concept figure: a frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows](figures/01-concept-schematic.png)

*Figure 1: A frozen EEG encoder feeds forecasting heads that estimate whether a seizure will occur within a horizon, evaluated with seizure prediction and onset windows. (Editable Mermaid source: [figures/concept_figure.md](figures/concept_figure.md).)*

---

![Data collection and measurement workflow: long-term scalp EEG recordings are annotated with seizure onset times, creating labeled pre-seizure and inter-seizure segments](figures/02-data-collection.png)

*Data workflow: Long-term scalp EEG recordings are annotated with seizure onset times, creating labeled pre-seizure and inter-seizure segments.*

## Start here: the math toolkit from zero

Every idea in this document is built from these pieces. Each is defined in
plain words with a tiny example; the symbols are only shorthand.

- **Variable** — a letter standing in for a number we haven't fixed. "The
  warning came $`t`$ minutes early" — $`t`$ is the variable.
- **Function** — a fixed rule turning an input into an output, written
  $`f(x)`$. If $`f(x) = 3 - x/2`$, then $`f(0) = 3`$ and $`f(3) = 1.5`$.
- **Iterated map** — applying the same function again and again, each
  output becoming the next input: $`x_{t+1} = f(x_t)`$. Starting at 0 with
  the rule above gives $`0 \to 3 \to 1.5 \to 2.25 \to \dots`$
- **Fixed point** — a value the rule leaves unchanged: $`f(x_*) = x_*`$.
  For $`f(x) = 3 - x/2`$, the fixed point is $`x_* = 2`$ because
  $`3 - 2/2 = 2`$; the iteration above settles onto it.
- **Probability as a fraction of cases** — count favorable cases, divide
  by all cases. If row PRE goes to ICTAL in 3 of 10 recorded steps, the
  probability is $`3/10`$.
- **log2 (logarithm base 2)** — the number of yes/no questions needed to
  find one option among $`n`$ equally likely ones: $`\log_2(4) = 2`$.
- **Entropy** — the average number of yes/no questions needed to pin down
  a random outcome, in bits. A certain outcome costs 0 bits; a uniform
  pick among 4 states costs $`\log_2(4) = 2`$ bits.
- **Sensitivity** — of all real events, the fraction we caught:
  $`\mathrm{TP}/(\mathrm{TP}+\mathrm{FN})`$. 16 of 20 seizures warned:
  sensitivity $`= 0.8`$.
- **False-alarm rate** — how often we warn with no event, per unit time.
  6 empty warnings over 100 hours is $`0.06`$ alarms/hour.
- **AUROC** — the probability that a random positive case outranks a
  random negative one; count winning pairs, divide by all pairs. 8 wins
  of 9 pairs: AUROC $`= 8/9 \approx 0.89`$.
- **Calibration** — predicted probabilities match reality: of the moments
  the model says "70% risk," about 70% should end badly. If it says 70%
  on 100 occasions and 68 turn out real, it is nearly calibrated.
- **Weighted average / vote** — an average where inputs count unequally,
  with weights summing to 1. Equal votes on 2 and 6 give 4; a 3:1 vote
  gives 3.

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

### The many roads to an EEG signal

**Road 1 — Automata: the signal as a transition table.** Bin each sample
into a few states — L (below 0), M (zero), H (above 0) — and tally which
state follows which. Our toy wiggle is the walk M,H,M,L,M,H,M,L, whose
table reads: H→M always, L→M always, M→H half the time and M→L half the
time. A *rhythm* is a short loop in this table (M→H→M→L→M, period 4 = the
2 Hz wiggle), and a *seizure* is the table collapsing into a tight,
stubborn loop that ignores the usual alternatives. *Worked example:* in
M,H,M,L the symbol M appears twice, followed by H once and L once, so row
M gets one tally in each of columns H and L. *What it buys you:* "the
brain shifted state" becomes literally a change of rows in a small table —
the core mental image of this whole paper. *What it costs you:* binning
throws away amplitude; a giant spike and a gentle bump can both be "H".

**Road 2 — Information theory by counting: predictability as questions
remaining.** How many yes/no questions does it take to guess the next
state? If 4 states are equally likely, log2(4) = 2 questions; if the next
state is certain given the current one, 0 questions. In symbols, for outcome
probabilities $`p_1, \dots, p_n`$:

```math
H = -\sum_i p_i \log_2 p_i
```

Check it on the uniform 4-state case: each $`p_i = 1/4`$ and $`\log_2(1/4) = -2`$, so $`H = -4 \times (1/4) \times (-2) = 2`$ bits — the counting answer.
*Worked example:* in
the deterministic cycle M→H→M→L→M…, once you see M you know H comes next:
0 extra questions, entropy 0 bits. A calm channel that picks among 4
states uniformly costs 2 bits per step. Seizure rhythms drop toward the
deterministic end; background EEG sits higher. *What it buys you:*
"pre-seizure brain becomes more orderly" — one of the oldest forecasting
hypotheses [14] — becomes a countable number, not a metaphor. *What it
costs you:* plain entropy ignores order (a shuffled list scores the same
as a cycle); you must count *conditional* on the previous state.

**Road 3 — Graph theory: the seizure as a spreading infection on the
electrode network.** Electrodes are nodes; edges join neighbors on the
scalp. Background activity is scattered small fires; a seizure is a fire
that catches edge after edge. *Worked example:* on the path a–b–c–d, if
the storm starts at b and spreads one edge per second, node c is seized at
t=1, d at t=2, while a was already burning at t=0 — so "spread across
electrodes" is just counting graph distance from the ignition node. *What
it buys you:* "the seizure spread" becomes measurable (how many nodes, how
fast along edges), and focal versus generalized onset becomes "one
ignition point versus many." *What it costs you:* the static scalp graph
misses that true coupling is through the brain, not along the skin.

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

### The many roads to "the future" — what forecasting even means

**Road 1 — Discrete iterated maps: tomorrow as a rule applied to today.**
Replace the idea of continuous dynamics with a table of repeated rule
applications: next value = f(current value). In symbols, an iterated map is

```math
x_{t+1} = f(x_t)
```

Take $`f(x) = 3 - x/2`$, start at
x = 0: then 0 → 3 → 1.5 → 2.25 → 1.875 → 2.0625 → …, settling on 2 (a
*fixed point*: f(2) = 2 — in symbols, $`x_*`$ with $`f(x_*) = x_*`$).
A forecasting model is exactly this: a learned
rule f mapping "recent EEG summary" to "next EEG summary," iterated to see
where the trajectory heads. *Worked example:* with f(x) = x + 1, starting
at 0, three steps give 0,1,2,3 — a system drifting away, never settling;
that is the shape of "runaway" dynamics. *What it buys you:* stability,
drift, and runaway become things you can watch in a five-row table, no
differential equations anywhere. *What it costs you:* one number is a
toy; real EEG summaries have hundreds of coordinates, and the rule is
learned, so its errors compound with each iteration.

**Road 2 — Automata: the patient as a finite-state machine with a dreaded
state.** Give the brain states — say CALM, PRE (pre-seizure), ICTAL
(seizure), POST — and a transition table per time step: CALM usually goes
to CALM, sometimes to PRE; PRE goes to ICTAL with some chance, back to
CALM otherwise. *Worked example:* suppose row PRE reads {ICTAL: 3 tallies,
CALM: 7 tallies} from historical data; then being in PRE carries a 3/10
chance of seizure next step versus, say, 1/1000 from CALM. Forecasting =
detecting *which row you are in* before the bad transition fires. *What it
buys you:* the SPH/SOP rules of Section 3 become natural — they are
statements about timing relative to the ICTAL transition — and "does this
patient have a PRE state at all?" is a well-posed question. *What it costs
you:* the states and their boundaries are imposed by us; the brain does
not come with labeled boxes, and a bad state definition dooms the table.

**Road 3 — Geometry: forecasting as watching a point drift toward a bad
region.** Summarize each minute of EEG as a point (say, two numbers:
rhythmicity and synchrony). Calm minutes wander a familiar cloud; if the
point starts marching along a consistent track toward a known "seizure
corner," that march is the warning sign. *Worked example:* points
(1,1), (1.5,1.4), (2,2.1), (2.6,2.7) — each step adds roughly (0.5,0.6);
three more steps land near (4.1,4.5), inside a danger zone defined as
x > 4 and y > 4, so you extrapolate and warn. *What it buys you:*
forecasting becomes visible as *trajectory and direction*, not just
position — you can be inside the safe cloud yet clearly heading out.
*What it costs you:* extrapolation assumes the drift continues; if the
point wanders back, you just raised a false alarm.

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

### The many roads to grading a warning

**Road 1 — Sets and logic: correctness as interval membership.** A warning
opens the time interval [now, now+SOP]; the forecast is correct exactly
when the seizure's onset time is a member of that interval and the warning
time is not a member of the SPH buffer. *Worked example:* warning at 19:20
opens [19:20, 19:50]; onset 19:47 ∈ [19:20, 19:50], and 19:20 ∉ [19:37,
19:47], so both membership tests pass — correct. The 19:15 warning opens
[19:15, 19:45] and 19:47 ∉ that interval — false alarm. *What it buys
you:* grading reduces to two ∈ tests you can audit by hand on one line.
*What it costs you:* intervals have hard edges — an onset 1 minute late
flips the verdict entirely, which is why SOP must be chosen clinically,
not conveniently.

**Road 2 — Probability as frequencies: the event-level 2×2 table.** Over a
long recording, count: seizures with a timely warning (hits), seizures
without one (misses), warnings with no seizure (false alarms), quiet hours
left quiet. *Worked example:* 20 seizures, 16 warned in time, 4 missed;
6 warnings total were false alarms over 100 hours → sensitivity 16/20 =
80%, false-alarm rate 6/100 = 0.06/hour. In symbols:

```math
\text{sensitivity} = \frac{\text{hits}}{\text{hits} + \text{misses}} = \frac{16}{16 + 4} = 0.80, \qquad \text{false-alarm rate} = \frac{\text{false alarms}}{\text{hours}} = \frac{6}{100} = 0.06/\text{hour}
```

*What it buys you:* the two
numbers a patient actually lives with, each a plain ratio of counts.
*What it costs you:* the table hides *when* — two systems with identical
rows can differ wildly in latency, which is a separate axis.

**Road 3 — Game theory: evaluation as an adversary who times the seizure.**
Grade a warning system as if an opponent chose, after seeing the system's
rule, the worst legal moment for the seizure to strike. A system that only
wins when the seizure conveniently lands mid-SOP will lose this game; a
robust one wins regardless. *Worked example:* your rule warns whenever a
risk score exceeds 0.8; the adversary places the onset 1 minute past the
SOP of your warning — your "success" flips to a false alarm, so the design
goal becomes warnings that track *approach*, not lucky timing. *What it
buys you:* explains why this paper fixes SPH/SOP in advance and reports
worst-case leave-patient-out results — the adversary is built into the
protocol. *What it costs you:* worst-case grading is pessimistic; real
patients are not adversaries, just uncooperative.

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

### The many roads to the sensitivity/alarm trade-off

**Road 1 — Frequencies: one slider, two cells.** A warning threshold moves
counts between the cells of the 2×2 table and nowhere else. *Worked
example:* lowering the threshold catches the 4th seizure (sensitivity 75% →
100%) but converts 11 quiet hours' warnings from "not issued" to "issued"
(false alarms 10 → 22). Nothing else changed — the trade-off *is* the cell
migration. *What it buys you:* you can trace any claimed improvement to
exactly which counts moved. *What it costs you:* says nothing about
whether a *better model* could shift the whole frontier, not just slide
along it.

**Road 2 — Geometry: the operating curve as a frontier.** Plot every
threshold as a point (false-alarms/hour on x, sensitivity on y); the
system's quality is how close the frontier gets to the corner (0 alarms,
100% catch). *Worked example:* system A's points pass through (1, 0.75)
and system B's through (12, 1.0); draw both frontiers and A's may lie
strictly above B's at every x — A is better everywhere, and threshold
choice is then a lifestyle decision, not an accuracy one. *What it buys
you:* fair comparison at a glance — never compare two single points at
different x. *What it costs you:* the curve is estimated from finite
seizures; with 20 events the frontier is a wobbly sketch.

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
— 0.5 is coin-flip, 1.0 is perfect. In symbols, with $`S_{+}`$ a random
pre-seizure score and $`S_{-}`$ a random calm one:

```math
\mathrm{AUROC} = P\left(S_{+} > S_{-}\right)
```

and our 8 winning pairs out of 9 are the counted estimate $`8/9 \approx 0.89`$.
It summarizes ranking at every threshold
at once. Caveat: on continuous recordings, window-level AUROC can look great
while event-level SPH/SOP performance is poor [14] — which is why Section 3's
event rules, not AUROC, are this paper's primary scoreboard.

### The many roads to ranking quality

**Road 1 — Counting pairs: the tournament.** The 8/9 count above is the
whole theory: every positive plays every negative, AUROC is the win rate.
*Worked example:* the .35 P loses to the .60 C and beats the .05 C and
.15 C (2 wins); the .75 and .90 P's win all 3 each; total 8 of 9. *What it
buys you:* a threshold-free grade from pure counting. *What it costs you:*
when P's are rare, most C's are easy wins, and a gaudy win rate can
coexist with useless precision (of all times it alarmed, the fraction that
were real) — the exact trap Section 4 warns about.

**Road 2 — Information by counting: what the score tells you.** Ask how
many yes/no questions about the window's label the score answers. A
useless score answers 0; a perfect one answers all. *Worked example:* 9
windows, 3 P and 6 C: before seeing scores, guessing a window's label
takes log2(9) − (3/9)·log2(3) − (6/9)·log2(6) ≈ 0.92 questions on average.
After thresholding at 0.5, the "high" group holds 3 P and 1 C — within it
the uncertainty is about (1/4)·2 = 0.81 questions, and weighted with the
clean "low" group the remaining uncertainty drops below 0.92 — the score
answered a fraction of a question. *What it buys you:* a currency in
which ranking, calibration — when the model says 70%, it should be right
about 70% of the time; in symbols, $`P(\text{event} \mid \hat{p} = 0.7) = 0.7`$ —
and rarity can be compared on one scale.
*What it costs you:* the arithmetic gets fussy, and bits are less
intuitive at the bedside than "alarms per day."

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

### The many roads to learning without labels

**Road 1 — Automata: grammar as a learned transition table.** Filling the
`?` works because the walk M,H,M,L,?,M,H,M,L has a near-deterministic
table: L→M always. *Worked example:* tally the visible transitions; row L
reads "next = M, 1/1", so the mask after L is filled with M by table
lookup — pretraining is tallying such tables over 60,000 recordings until
the counts encode EEG's grammar. *What it buys you:* "the model learned
rhythm grammar" is concrete — it learned which states follow which.
*What it costs you:* one-step tables see no long-range drift, and drift
over minutes is precisely the pre-seizure signal we care about; that is
what the transformer — a layer that lets each position in a sequence look
at (attend to) other positions before summarizing — adds over the raw
table.

**Road 2 — Graph theory: reconstruction as neighborhood voting.** The
scalp is a graph; masking hides a node and its neighbors vote on the
answer. *Worked example:* on a–b–c–d, hide c; neighbors b = 2 and d = 6
vote, the naive guess is their average (2+6)/2 = 4, and training replaces
the naive average with learned vote weights. *What it buys you:* explains
in one picture why masking *channels* (whole nodes) teaches cross-electrode
structure while masking tiny patches lets the model cheat from within a
channel. *What it costs you:* the fixed neighborhood is a stand-in;
learned attention — each position weighting how much to look at the other
positions — effectively re-draws the edges per window.

**Road 3 — Geometry: pretraining as map-making.** The encoder turns each
window into a point, and pretraining arranges the map so that windows with
similar structure become neighbors. *Worked example:* two noisy windows
from the same rhythmic stretch land at (1,1) and (1.1,0.9) — distance
sqrt(0.01+0.01) ≈ 0.14 — while a seizure window lands at (4,4), distance
about 4.2; downstream, the forecaster only has to watch for points
leaving the calm neighborhood (Road 3 of Section 2). *What it buys you:*
transfer is literal — the same map serves detection, forecasting, and the
risk and fairness papers. *What it costs you:* a beautiful map can still
lack the one coordinate (slow pre-ictal drift) that forecasting needs;
map quality is necessary, not sufficient.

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

### The many roads to "does it generalize to a new patient?"

**Road 1 — Sets: the patient split as a disjointness check.** Train and
test must be disjoint *as sets of patients*: {p1..p8} ∩ {p9, p10} = ∅.
*Worked example:* if patient p7's second night leaks into the test fold,
the intersection is {p7} ≠ ∅ and the result is void; the harness computes
this intersection and refuses to proceed. *What it buys you:* a
mechanical, unforgeable audit of the most common self-deception in this
field [14]. *What it costs you:* disjointness guards identity, not
similarity — two related patients recorded on the same ward may still be
near-duplicates in effect.

**Road 2 — Frequencies: per-patient scoreboards.** With 10 held-out
patients, you get 10 little 2×2 tables, not one. *Worked example:*
sensitivities 0.9, 0.85, 0.8, 0.75, 0.7, 0.6, 0.5, 0.4, 0.2, 0.1 — the
average (0.59) hides the truth that the system is excellent for 4 patients
and useless for 3; report the spread, not just the mean. *What it buys
you:* "how much variance is patient-specific?" — a core research question
of this paper — is just the width of ten numbers. *What it costs you:*
small per-patient counts make each table noisy; honesty requires showing
the noise, not averaging it away.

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

## Learn more (verified links)

- [Electroencephalography (Wikipedia)](https://en.wikipedia.org/wiki/Electroencephalography) — what EEG records, how electrodes are placed, and why seizures are visible in it.
- [Entropy (information theory) (Wikipedia)](https://en.wikipedia.org/wiki/Entropy_(information_theory)) — the "questions remaining" measure of predictability, with worked coin-flip arithmetic.
- [Receiver operating characteristic (Wikipedia)](https://en.wikipedia.org/wiki/Receiver_operating_characteristic) — ROC curves and the proof that AUROC equals the pairwise win probability used in Section 5.
- [Calibration (statistics) (Wikipedia)](https://en.wikipedia.org/wiki/Calibration_(statistics)) — why "70% risk" warnings should come true 70% of the time, and how calibration is measured.
- [Self-supervised learning (Wikipedia)](https://en.wikipedia.org/wiki/Self-supervised_learning) — the fill-in-the-blank training recipe behind the encoder this paper reuses.
- [3Blue1Brown: Neural Networks](https://www.3blue1brown.com/topics/neural-networks) — gentle animated lessons on how networks and training work, no prerequisites.

## Choosing your road

- If you think in **code and state machines**, take the automata road:
  signals and patients are transition tables; forecasting is knowing which
  row you are on.
- If you think in **step-by-step rules**, take the iterated-map road:
  tomorrow = f(today), and instability is a table that runs away.
- If you think in **pictures**, take the geometry road: minutes are points,
  forecasting is watching drift toward a danger corner, thresholds are
  frontiers.
- If you think in **who is connected to whom**, take the graph road: a
  seizure is a fire spreading along edges.
- If you think in **counts and base rates**, take the frequency road: every
  claim must survive a 2×2 table and a per-patient scoreboard.
- If you think in **worst cases**, take the game-theory road: judge a
  warning system by how it fares against an adversarial clock.

## References

Citations [1], [5], [11], [14] are reused verbatim from
[INTRODUCTION.md](INTRODUCTION.md) in this repository (Obeid & Picone 2016,
TUEG; Devlin et al. 2019, BERT; Shah et al. 2018, TUSZ; Mormann et al. 2007,
seizure-prediction review).