"""Selectivity (share of correct answers submitted unchanged minus share of wrong ones), from the tables in data/.

  python reproduce/selectivity.py

Standard library only. It recomputes the AOJ-based counts and gaps of the attributed answer, the decisions with exactly
one runnable answer, the last runnable answer and every runnable answer, and checks them against results/selectivity.json.
"""
import csv, json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
read = lambda n: list(csv.DictReader(open(os.path.join(ROOT, "data", n), encoding="utf-8")))
KINDS = ("sample", "aoj_cases", "aoj_verdict")
A = {a["answer_id"]: a for a in read("answers.csv")}
D = read("decisions.csv")
P = json.load(open(os.path.join(ROOT, "results", "selectivity.json")))


def correct(a):
    return a["answer_compiles"] == "1" and all(a[f"answer_{k}_passed"] == a[f"answer_{k}_n"] for k in KINDS)


def same(a):
    return float(a["similarity_to_next_submission"]) >= 0.99


clear = [x for x in D if x["attribution_rule"] != "ambiguous"]
pairs = lambda X: [(correct(A[x["attributed_answer_id"] or x["last_answer_id"]]), x["use"] == "unchanged") for x in X]
units = {"attributed": pairs(clear),
         "one_answer": pairs([x for x in clear if x["scorable_answers"] == "1"]),
         "last_answer": [(correct(A[x["last_answer_id"]]), same(A[x["last_answer_id"]])) for x in D],
         "every_answer": [(correct(a), same(a)) for a in A.values() if a["scorable"] == "1" and a["similarity_to_next_submission"]]}
good = 0
for u, v in units.items():
    c, w = ([s for ok, s in v if ok is b] for b in (True, False))
    got = [[sum(c), len(c)], [sum(w), len(w)], round(sum(c) / len(c) - sum(w) / len(w), 4)]
    exp = [P[u]["aoj"][k] for k in ("correct", "wrong", "gap")]
    good += got == exp
    print("ok  " if got == exp else "DIFF", u, got, "" if got == exp else exp)
print(f"{good} of {len(units)} units match results/selectivity.json")
raise SystemExit(good != len(units))
