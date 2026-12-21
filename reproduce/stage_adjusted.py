"""Selectivity within assistant stages and answers passed over, from the tables in data/.

  python reproduce/stage_adjusted.py

Standard library only. It recomputes the AOJ-based counts and differences per stage, the stage-adjusted differences (the
within-stage differences weighted by the number of decisions or answers at each stage), and how often wrong answers that fail
or pass the samples were passed over, and checks them against results/stage_adjusted.json.
"""
import csv, json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
read = lambda n: list(csv.DictReader(open(os.path.join(ROOT, "data", n), encoding="utf-8")))
KINDS = ("sample", "aoj_cases", "aoj_verdict")
A = {a["answer_id"]: a for a in read("answers.csv")}
D = read("decisions.csv")
P = json.load(open(os.path.join(ROOT, "results", "stage_adjusted.json"), encoding="utf-8"))["selection"]


def ok(a, kinds=KINDS):
    return a["answer_compiles"] == "1" and all(a[f"answer_{k}_passed"] == a[f"answer_{k}_n"] for k in kinds)


def stage(a):
    return a["stage"] if a["stage"] in ("1", "2") else "3+"


def table(rows):
    """rows: (stage, group, outcome)"""
    out, total, weighted = {}, 0, 0.0
    for s in ("1", "2", "3+"):
        y, n = ([o for t, g, o in rows if t == s and g is b] for b in (True, False))
        diff = sum(y) / len(y) - sum(n) / len(n)
        out[s] = dict(yes=[sum(y), len(y)], no=[sum(n), len(n)], difference=round(diff, 4))
        total, weighted = total + len(y) + len(n), weighted + (len(y) + len(n)) * diff
    out["stage_adjusted"] = dict(difference=round(weighted / total, 4))
    return out


F = [a for a in A.values() if a["scorable"] == "1" and a["similarity_to_next_submission"]]
last = {x["last_answer_id"] for x in D}
passed = lambda a: a["answer_id"] not in last
clear = [x for x in D if x["attribution_rule"] != "ambiguous"]
dec = [(A[x["attributed_answer_id"] or x["last_answer_id"]], x["use"] == "unchanged") for x in clear]
got = {
    "submission level": (table([(stage(a), ok(a), u) for a, u in dec]), P["aoj"]["submission_level"]),
    "answer level": (table([(stage(a), ok(a), float(a["similarity_to_next_submission"]) >= 0.99) for a in F]), P["aoj"]["answer_level"]),
    "passed over, wrong against correct": (table([(stage(a), not ok(a), passed(a)) for a in F]), P["aoj"]["passed_over"]),
    "wrong answers passed over, sample-failing against sample-passing": (
        table([(stage(a), not ok(a, ("sample",)), passed(a)) for a in F if not ok(a)]), P["wrong_answers_passed_over_by_sample_result"])}
good = n = 0
for name, (g, want) in got.items():
    for s, v in g.items():
        w = {k: want[s][k] for k in v}
        same = all(abs(v[k] - w[k]) < 2e-4 if k == "difference" else v[k] == w[k] for k in v)
        good, n = good + same, n + 1
        print("ok  " if same else "DIFF", name, "stage", s, v, "" if same else w)
print(f"{good} of {n} rows match results/stage_adjusted.json")
raise SystemExit(good != n)
