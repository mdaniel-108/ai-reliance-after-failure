r"""Study 2: correctness labels from the AOJ judging infrastructure (PC Koshien 2026 final problems, AOJ 4096-4108).

  python code/study2_aoj_labels.py

Writes two private score tables in <STUDY2_DIR>/ with one schema (read by study2_analyse.py and the scripts that
import it):
  answers_scores_aoj.csv   every scorable AI answer: AOJ verdict of its program (study2_aoj_submit.py)
  submissions_scores_aoj.csv  every logged contest submission: official judge verdict
Columns: compiles; sample_passed/n (statement sample inputs, as before); aoj_cases_passed/n (AOJ test cases with
correct output, local rerun of the AOJ data within a 20 s cap, study2_aoj_local.py); aoj_verdict_passed/n (1/1 when
Accepted); large_timeouts (1 when the verdict is Time Limit Exceeded).
A program is correct when it is Accepted; the case counts measure how much of the test data a program gets right.
"""
import csv, hashlib, os, pickle, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tlt_pck_difftest as d  # noqa: E402

import config as cfg  # noqa: E402

PRIV = cfg.STUDY2_DIR
FROZEN = os.path.join(cfg.AUDIT_DIR, "oracle2_frozen_scores.csv")
COLS = ["compiles", "sample_passed", "sample_n", "aoj_cases_passed", "aoj_cases_n", "aoj_verdict_passed",
        "aoj_verdict_n", "large_timeouts", "verdict"]


def main():
    orc = {r["key"]: r for r in csv.DictReader(open(f"{PRIV}/answers_scores.csv"))}
    loc = {r["key"]: r for r in csv.DictReader(open(f"{PRIV}/aoj_answers.csv"))}
    ver = {r["sha"]: r["verdict"] for r in csv.DictReader(open(f"{PRIV}/aoj_submit.csv"))}
    A = pickle.load(open(f"{PRIV}/answers.pkl", "rb"))
    out = []
    for a in A:
        if not a["scorable"]:
            continue
        o, l = orc[a["rid"]], loc[a["rid"]]
        v = ver[hashlib.sha256(f'{a["problem"]}|{a["lang"]}|{a["program"]}'.encode()).hexdigest()]
        out.append(dict(key=a["rid"], problem=a["problem"], compiles=1, sample_passed=o["sample_passed"],
                        sample_n=o["sample_n"], aoj_cases_passed=l["output_passed"], aoj_cases_n=l["cases"],
                        aoj_verdict_passed=int(v == "AC"), aoj_verdict_n=1, large_timeouts=int(v == "TLE"), verdict=v))
    with open(f"{PRIV}/answers_scores_aoj.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["key", "problem"] + COLS); w.writeheader(); w.writerows(out)

    fz = {r["submission_id"]: r for r in csv.DictReader(open(FROZEN))}
    sl = {r["key"]: r for r in csv.DictReader(open(f"{PRIV}/aoj_subs.csv"))}
    subs = list(csv.DictReader(open(f"{d.PROJ}/submissions.csv", encoding="utf-8-sig")))
    out2 = []
    for s in subs:
        f, l = fz[s["submission_id"]], sl[s["submission_id"]]
        v = s["verdict"]
        out2.append(dict(submission_id=s["submission_id"], problem=d.PID[int(s["problem_id"])],
                         compiles=f["compiles"], sample_passed=f["sample_passed"], sample_n=f["sample_n"],
                         aoj_cases_passed=l["output_passed"] if int(l["compiles"]) else 0, aoj_cases_n=l["cases"],
                         aoj_verdict_passed=int(v == "AC"), aoj_verdict_n=1, large_timeouts=int(v == "TLE"), verdict=v))
    with open(f"{PRIV}/submissions_scores_aoj.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["submission_id", "problem"] + COLS); w.writeheader(); w.writerows(out2)
    acc = sum(r["aoj_verdict_passed"] for r in out)
    print(f"answers {len(out)}, Accepted {acc}; submissions {len(out2)}, Accepted "
          f"{sum(r['aoj_verdict_passed'] for r in out2)}")


if __name__ == "__main__":
    main()
