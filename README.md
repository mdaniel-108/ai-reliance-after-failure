# Human–AI co-creation after failure: reliance, verification, and recovery

Analysis code, pseudonymised code-free data, aggregate results and figures for the
manuscript *Human–AI Co-Creation After Failure: Reliance, Verification, and Recovery*.

Archived on Zenodo: [10.5281/zenodo.25471247](https://doi.org/10.5281/zenodo.25471247) (this DOI always leads to the latest version).

The study follows every answer an AI assistant gave after a failed submission in one four-hour AI-permitted programming
session (21 participants, 13 contest problems). The session ran at the same time as the official final of PC Koshien 2026,
in a separate room of the same venue, on the same newly written problems. During the session, submissions went to the
contest's own judging system. After the contest, the 13 problems were published on the Aizu Online Judge (AOJ) as
[problems 4096 to 4108](https://onlinejudge.u-aizu.ac.jp/challenges/sources/PCK/Final?year=2026), with the same statements and test cases. Each answer with runnable code was then evaluated on AOJ
and linked to the participant's next submission. The programs were submitted under a dedicated AOJ account, `ai_generated_pck2026`,
whose name marks the code as AI-generated.

> **No participant data are included.** There is no source code, prompt, assistant answer, timestamp, judge
> submission ID or account ID from the session in this repository. The session appears only as two pseudonymised,
> code-free tables in [`data/`](data/) (new random participant, failure, answer and decision IDs; rows shuffled).
> They are enough to recompute the RQ1 and RQ2 counts in the paper, except those on the use of the staged design (`results/design.json`), which need the request records; see [Reproducing the results](#reproducing-the-results).

## Repository layout

| Path | Contents |
|---|---|
| [`code/`](code/) | The full analysis pipeline (see [Pipeline](#pipeline)), including the AOJ submission and labelling scripts |
| [`data/`](data/) | Pseudonymised, code-free tables: `answers.csv` (895 answers) and `decisions.csv` (499 decisions) |
| [`results/`](results/) | Aggregate JSON outputs of every analysis, including the AOJ validation (`results/aoj_validation.json`) |
| [`figures/`](figures/) | The manuscript figures (PDF, with PNG copies for viewing) |
| [`reproduce/`](reproduce/) | Standard-library scripts that recompute the RQ1 and RQ2 counts, the selectivity (overall and within stages) and the results by problem difficulty from `data/` and check them against `results/` |

## Research questions and main results

All numbers below are in [`results/results.json`](results/results.json) unless another file is named.

| | Question | Result |
|---|---|---|
| RQ1 | How often is the AI's answer after a failure correct? | AOJ accepted 101 of 587 scorable answers (17.2%, 95% CI 14.7–19.9). Of the 486 wrong answers, 246 failed the statement's own sample inputs and 240 passed them. Correctness was higher from assistant stage 2 on, whether or not a PDF was in the conversation: at stage 2, 23 of 79 answers with a PDF (29.1%) and 28 of 92 without one (30.4%) were correct. PDF attachment opened at the sixth request on a problem, together with stage 2: 0 of 895 earlier requests and 421 of 872 later ones had a PDF, while at least 466 of the 895 already contained the statement as text (`results/design.json`). |
| RQ2 | Do participants rely on the answer appropriately? | At submission, correct and wrong answers were submitted unchanged at similar rates (92 of 97 and 376 of 400), a selectivity of 0.8 percentage points (95% CI −3.3 to 5.5), and 0.0 points (95% CI −6.5 to 6.6) after adjusting for the stage. Over every runnable answer followed by a submission, selectivity was 11.3 points (95% CI 2.4 to 21.5), since participants passed over 78 answers by asking again, 74 of them wrong (`results/selectivity.json`). Adjusted for the stage, it was 8.6 points (95% CI −1.1 to 21.2), and wrong answers that failed a sample were passed over more often than wrong answers that passed the samples (8.9 points, 95% CI 3.1 to 17.2; `results/stage_adjusted.json`). Over-reliance (a wrong answer used, next submission still wrong) covered 381 of 497 decisions (76.7%, 95% CI 72.1–80.4); under-reliance covered 3. In 6 decisions with unchanged use, the AOJ verdict of the answer and the contest judge's verdict of the submission differed (`verdict_mismatch`). Unchanged use was similar at every level of problem difficulty (94.7%, 92.5% and 94.8% at low, medium and high difficulty, rated by the contest organizers). Of the 376 wrong answers submitted unchanged, 147 passed more AOJ test cases than the failed program (39.1%), 130 the same number and 99 fewer; 146 failed a case that the failed program had passed (`results/difficulty.json`). |
| RQ3 | Does self-reported checking match behavior? | Five questionnaire items compared with logged behavior for 19 participants (`results/results.json`, key `RQ3`; correlations only, no responses). |
| RQ4 | Can a warning flag over-reliance before submission? | Running the sample inputs would have flagged 174 of the 381 over-reliance events. Among answers that passed the samples, a learned warning held out by participant flagged 68.8% of the wrong ones at a 17.8% false-alarm rate, more than a stage-only rule (difference 0.296, 95% CI 0.207 to 0.371), and reached an AUC of 0.77 held out by problem. Without problems 10 and 11 the difference was 0.169 (95% CI 0.057 to 0.266). With the labels of the independent oracle, the warning did not exceed the stage-only rule (`results/stage_adjusted.json`). |
| RQ5 | What happens after the judge rejects an AI answer? | After 378 rejected unchanged submissions, unchanged use stayed high (170 of 178 decisions with three or more earlier rejections, `results/additional_1.json`). Of the 109 participant–problem pairs with such a rejection, 92 were later solved (84.4%, 95% CI 71.6 to 94.1), after a median of 6.5 minutes (`results/recovery.json`). |

Two minimum-size gates were not met: G1 (only 9 adapted decisions, against a minimum of 50) and G2 (the under-reliance cell held 3
decisions from 3 participants, against 30 from 8). RQ2 is therefore reported descriptively. The additional analyses (response to rejection, echo, escalation,
timing and weighting, answer arrival before the next submission, loop ends, same-request echo, matched false-alarm rates, posterior predictive check) are in `results/additional_1.json` to `additional_6.json`. Every main result with the independent oracle (696 inputs) as a second correctness source is in `results/oracle_labels/`, and the agreement of the two answer labels in `results/oracle_vs_aoj.json`.

## Figures

Captions follow the manuscript. Participants appear only as anonymous ranks, never as IDs.

**RQ1.** (a) Share of runnable answers accepted by AOJ by stage, with participant-cluster 95% intervals;
(b) answer classes by stage, with counts.

![RQ1 by stage](figures/F4_rq1_stage.png)

**RQ2.** (a) Use of the answer in the 497 decisions by answer class; bars give the counts of unchanged use, and adapted
and not-used decisions are summed above each bar. (b) By stage, the share of runnable answers that were correct
(answers) and the shares of decisions with unchanged use and with over-reliance (decisions), with participant-cluster
95% intervals.

![Use by class and stage](figures/F12_use_by_class_stage.png)

**RQ2.** (a) Over-reliance under each correctness source; (b) per participant, ranked, marker size
proportional to the number of decisions.

![Over-reliance](figures/F5_over_reliance.png)

**RQ2.** Counts of over-reliance events per participant (ranked, anonymous) and problem.

![Heatmap](figures/F8_heatmap.png)

**RQ4.** Warning rules in ROC space, held out by participant; the stage-only rule has five operating points (squares).

![Warning](figures/F10_warning.png)

**RQ4.** Hit rate of the learned warning minus that of the stage-only rule at the stage rule's false-alarm rate, held
out by participant, with participant-bootstrap 95% intervals.

![Matched false-alarm rates](figures/F13_matched_fa.png)

**RQ4.** Over-reliance events that the sample check and the learned warning would have flagged, under the two
answer-level correctness sources.

![Coverage of the two checks](figures/F15_checks.png)

**After rejection.** (a) Share of decisions in which the next answer was submitted unchanged, by the number of earlier
rejected unchanged AI submissions on the problem; (b) share of next requests that moved to a higher assistant stage,
among those at which a higher stage was open. Participant-cluster 95% intervals.

![Adaptation](figures/F6_adaptation.png)

**Loops.** (a) Share of the 136 loops of rejected unchanged AI submissions that reach a given length; (b) the next
action after each of the 378 rejections, with participant-cluster 95% intervals.

![Loops](figures/F7_loops.png)

**Timing.** Time from the answer's arrival to the next submission for unchanged submissions: (a) by answer class;
(b) by the number of earlier rejections. Boxes span the interquartile range; lines mark the median.

![Timing](figures/F9_timing.png)

**Recovery.** Share of the 109 participant–problem pairs solved, by the time since the first rejected unchanged AI
submission.

![Recovery](figures/F14_recovery.png)

**Weighting.** Main rates pooled, with every participant weighted equally and with every problem weighted equally.

![Weighting](figures/F11_weighting.png)

## Reproducing the results

From the released files (Python 3.9 or later, standard library only):

```
python reproduce/reproduce_rq1_rq2.py
```

The script rebuilds the answer classes and the reliance categories from `data/` and checks 37 counts, numerators and
denominators against `results/results.json` (bootstrap intervals are not recomputed, because they depend on the order
of participants). Expected last line: `37 of 37 checks match results/results.json`.

`python reproduce/selectivity.py` (standard library) recomputes the AOJ-based selectivity for four units of analysis (the
attributed answer, decisions with exactly one runnable answer, the last runnable answer and every runnable answer) and
checks it against `results/selectivity.json`. Expected last line: `4 of 4 units match results/selectivity.json`.

`python reproduce/stage_adjusted.py` (standard library) recomputes selectivity within each stage, the stage-adjusted differences and the
answers passed over, and checks them against `results/stage_adjusted.json`. Expected last line:
`16 of 16 rows match results/stage_adjusted.json`.

`python reproduce/difficulty.py` (standard library) recomputes, per level of problem difficulty, the correct answers under
AOJ, unchanged use and over-reliance, and checks them against `results/difficulty.json`. Expected last line:
`12 of 12 counts match results/difficulty.json`.

`python reproduce/within_participant_stage.py` (standard library) recomputes the within-participant stage comparison
in `results/within_stage.json`: unchanged use and over-reliance at stage 1 and at stages 2-5 for the participants
with decisions at both.

`python reproduce/use_by_class_and_stage.py` (standard library) recomputes `results/use_by_class_and_stage.json`: use
of the answer by answer class, and correctness, unchanged use and over-reliance by stage, with participant-cluster
bootstrap intervals.

The figures are rebuilt from the JSON results with `python code/study2_figures.py` (NumPy, Matplotlib).

## Pipeline

The full pipeline needs the private session records and is documented here so that every number can be traced to the
script that made it. Input locations are set in [`code/config.py`](code/config.py) through environment variables.

| Step | Script | Output |
|---|---|---|
| 1. Local test runs | `code/oracle2_gens/*.py`, `tlt_pck_difftest.py`, `tlt_pck_validate.py`, `tlt_pck_oracle2_freeze.py` | Statement sample inputs, the local run toolchain and the independent oracle of 696 inputs, the second correctness source (`results/oracle/`) |
| 2. Answers and decisions | `study2_decisions.py`, `study2_scorable_answers.py` | Use classification and attribution check (`results/use_validation.json`) |
| 3. Sample runs | `study2_score.py answers` (self-test: `selftest`) | Sample results of every scorable answer and submission |
| 4. AOJ evaluation | `study2_aoj_local.py fetch / subs / answers / compare`, `study2_aoj_submit.py all`, `study2_aoj_labels.py` | AOJ verdicts of the 585 distinct answer programs; local runs of AOJ's published test data that check AOJ against the contest judge (`results/aoj_validation.json`); label tables |
| 5. Main analyses | `study2_analyse.py` | RQ1–RQ4 (`results/results.json`) |
| 6. Baseline B2 | `study2_b2_generate.py` (local models, statement only), `study2_score.py b2`, `study2_aoj_submit.py all b2`, `study2_b2_analyse.py` | `results/b2_results.json` |
| 7. Additional analyses | `study2_additional1.py` to `study2_additional6.py` | `results/additional_1.json` to `additional_6.json` |
| 8. Independent-oracle results | `study2_oracle_vs_aoj.py`; steps 5 and 7 run with the oracle labels | `results/oracle_vs_aoj.json`, `results/oracle_labels/*.json` |
| 9. Recovery and selectivity | `study2_recovery.py`, `study2_selectivity.py` | `results/recovery.json`, `results/selectivity.json` |
| 10. Problem difficulty and progress | `study2_case_vectors.py` (every program on every AOJ test case), `study2_difficulty.py` | `results/difficulty.json` |
| 11. Use of the staged design | `study2_design.py` | `results/design.json` |
| 12. Within-stage selectivity, warning without problems 10 and 11, predicted correctness by stage | `study2_stage_adjusted.py` | `results/stage_adjusted.json` |
| 13. Figures | `study2_figures.py` | `figures/*.pdf` |
| Release tables | `export_pseudonymised.py` | `data/answers.csv`, `data/decisions.csv` |

`build_episode_audit.py` (log parsing) and `analyze_questionnaire.py` (questionnaire items, used for RQ3) provide
shared helper functions; `tlt_pck_oracle2.py` is the preliminary oracle run that the frozen oracle replaced.

The copies in `code/` differ from the versions used for the analyses only in file locations, which now come from
`config.py`, and in comments. The 26 generator files are byte-identical to the frozen
ones (their sha256 values are listed under `freeze_manifest_sha256` in `results/oracle/oracle2_frozen_validation.json`);
in the two writer scripts `_mk.py` and `_mk_x.py` only the first docstring line, which named a private folder, differs.

## What is not included

- Source code written by participants, prompts, assistant answers, editor events and timestamps.
- Judge submission IDs, account IDs and the questionnaire responses.
- The problem statements (contest copyright), the AOJ test data (downloadable from AOJ) and the full AOJ verdict of each program. The tables show whether AOJ accepted an answer
  and whether it exceeded the time limit.
- The manuscript itself.

## Ethics

The study was approved by the Ethics Committee of the University of Aizu, and participants gave written consent.
The pseudonymised tables contain no information that identifies a participant.
