# Aggregate results

Aggregates only: no participant code, prompt, answer or identifier. Per-participant values appear only as sorted,
anonymous distributions.

| File | Script | Contents |
|---|---|---|
| `results.json` | `code/study2_analyse.py` | RQ1 correctness (AOJ verdicts) and Bayesian model; RQ2 reliance table, categories, gates G1 and G2, AOJ-vs-contest-judge check (keys named `oracle` hold the AOJ-based main labels), sensitivity; RQ3 self-report vs behavior; RQ4 gate G4, nested evaluation, C4, warning eligibility |
| `use_validation.json` | `code/study2_decisions.py` | Answers after a failure, decisions, answer attribution, use counts, G0 validation (no correctness information used) |
| `b2_results.json` | `code/study2_b2_analyse.py` | Baseline B2 (local models given the statement only), judged on AOJ |
| `aoj_validation.json` | `code/study2_aoj_local.py compare` | Local runs of AOJ's published test data on all 1,047 contest submissions (agreement with the contest judge) and on the scorable answers |
| `additional_1.json` | `code/study2_additional1.py` | Additional analyses E5.1 to E5.5 |
| `additional_2.json` | `code/study2_additional2.py` | Checks C1 to C6 and perspectives P (participants only as anonymous ranks) |
| `additional_3.json` | `code/study2_additional3.py` | Checks V1 to V4: echo, escalation with stage availability, exact reuse, stage composition |
| `additional_4.json` | `code/study2_additional4.py` | Checks T1 and T2: every answer followed by a submission, and every attributed or reference answer, arrived before that submission; loops that ended with no further submission |
| `additional_5.json` | `code/study2_additional5.py` | Check S1: same-request echo (answer compared with all participant text of the same request) and the main rates without such decisions |
| `additional_6.json` | `code/study2_additional6.py` | Checks M1 and M2: warning rules at matched false-alarm rates; posterior predictive check of the RQ1 model |
| `selectivity.json` | `code/study2_selectivity.py` | Selectivity (correct minus wrong answers submitted unchanged) for the attributed, single, first, last and every runnable answer, with AOJ and independent-oracle labels; answers passed over before a submission; recovery by the session time left |
| `stage_adjusted.json` | `code/study2_stage_adjusted.py` | Selectivity and answers passed over within each stage and adjusted for the stage, with AOJ and independent-oracle labels; the warning with and without problems 10 and 11; predicted share of correct answers by stage, with and without the random intercept for the failure |
| `recovery.json` | `code/study2_recovery.py` | Problems solved after a rejected unchanged AI submission, by number of rejections, answer class and highest stage; time and submissions to the solution; comparison of the two correctness sources |
| `difficulty.json` | `code/study2_difficulty.py` | Difficulty ratings published by the contest organizers; correctness, unchanged use and over-reliance by level of difficulty, with differences and correlations; AOJ test cases gained and lost by wrong answers compared with the failed program (every case, AOJ's time limits) |
| `design.json` | `code/study2_design.py` | Use of the staged design: requests with a PDF or with the statement as text, before and from the sixth request on a problem; stage chosen when a higher one was open; correctness (AOJ and independent oracle) and unchanged use with and without a PDF |
| `use_by_class_and_stage.json` | `reproduce/use_by_class_and_stage.py` | Use by answer class; correctness, unchanged use and over-reliance by stage |
| `within_stage.json` | `reproduce/within_participant_stage.py` | Unchanged use and over-reliance at stage 1 vs stages 2-5 within participants |
| `oracle_vs_aoj.json` | `code/study2_oracle_vs_aoj.py` | Agreement between the AOJ verdict and the independent-oracle label of each runnable answer, per problem |
| `oracle_labels/*.json` | the same scripts as the files of the same name, run with the independent-oracle labels | Every main result with the independent oracle (696 inputs) as the correctness source for answers and next submissions (second correctness source) |
| `oracle/oracle2_input_validation.json` (independent oracle, second correctness source) | `code/tlt_pck_validate.py` | Validity of the candidate oracle inputs per problem |
| `oracle/oracle2_frozen_validation.json` | `code/tlt_pck_oracle2_freeze.py analyse` | Frozen oracle: inputs kept, time limits, specificity and sensitivity with 95% intervals, settings, machine, sha256 manifest |
| `oracle/oracle_validation.json` | `code/tlt_pck_oracle2.py score` | Preliminary oracle run, superseded by the frozen run |
