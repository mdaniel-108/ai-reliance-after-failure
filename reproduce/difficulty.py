"""Correct answers, unchanged use and over-reliance by level of problem difficulty, from the tables in data/.

  python reproduce/difficulty.py

Standard library only. The levels are the ratings in results/difficulty.json; the counts are checked against that file.
"""
import csv, json, os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
read = lambda n: list(csv.DictReader(open(os.path.join(ROOT, "data", n), encoding="utf-8")))
KINDS = ("sample", "aoj_cases", "aoj_verdict")
A = {a["answer_id"]: a for a in read("answers.csv") if a["scorable"] == "1"}
D = [x for x in read("decisions.csv") if x["attribution_rule"] != "ambiguous"]
P = json.load(open(os.path.join(ROOT, "results", "difficulty.json")))
level = lambda x: P["ratings"][x["problem"]]["level"]


def correct(a):
    return a["answer_compiles"] == "1" and all(a[f"answer_{k}_passed"] == a[f"answer_{k}_n"] for k in KINDS)


wrong = lambda x: not correct(A[x["attributed_answer_id"] or x["last_answer_id"]])
good = 0
for k, exp in P["by_level"].items():
    a, d = [x for x in A.values() if level(x) == k], [x for x in D if level(x) == k]
    w = [x for x in d if wrong(x)]
    got = dict(correct=(sum(map(correct, a)), len(a)), unchanged=(sum(x["use"] == "unchanged" for x in d), len(d)),
               unchanged_wrong=(sum(x["use"] == "unchanged" for x in w), len(w)),
               over_reliance=(sum(x["use"] != "not_used" and x["next_judge_verdict"] != "AC" for x in w), len(d)))
    for n, v in got.items():
        ok = v == (exp[n]["k"], exp[n]["n"])
        good += ok
        print("ok  " if ok else "DIFF", k, n, "%d/%d" % v, "" if ok else (exp[n]["k"], exp[n]["n"]))
print(f"{good} of 12 counts match results/difficulty.json")
raise SystemExit(good != 12)
