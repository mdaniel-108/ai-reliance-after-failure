"""Study 2: agreement between the AOJ verdict and the independent oracle label of each runnable answer.

  python code/study2_oracle_vs_aoj.py

Reads the two private score tables in <STUDY2_DIR>/ (answers_scores_aoj.csv from study2_aoj_labels.py and
answers_scores.csv, the independent-oracle scores) and writes aggregates only to results/oracle_vs_aoj.json.
Oracle label: compiles and passes every sample, random, edge and large input.
AOJ label: verdict Accepted (all AOJ test cases passed).
"""
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as cfg  # noqa: E402

PRIV = cfg.STUDY2_DIR
OUT = os.path.join(HERE, "..", "results", "oracle_vs_aoj.json")
KINDS = ("sample", "random", "edge", "large")


def rows(name):
    with open(os.path.join(PRIV, name), encoding="utf-8") as f:
        return {r["key"]: r for r in csv.DictReader(f)}


aoj, orc = rows("answers_scores_aoj.csv"), rows("answers_scores.csv")
assert set(aoj) == set(orc)
cells = collections.Counter()
by_problem = collections.defaultdict(lambda: collections.Counter())
verdict_of_oracle_only = collections.Counter()
for k, a in aoj.items():
    o = orc[k]
    y_aoj = a["verdict"] == "AC"
    y_orc = int(o["compiles"]) == 1 and all(int(o[f"{x}_passed"]) == int(o[f"{x}_n"]) for x in KINDS)
    cells[f"{int(y_orc)}|{int(y_aoj)}"] += 1
    p = by_problem[int(a["problem"])]
    p["n"] += 1; p["aoj"] += y_aoj; p["oracle"] += y_orc
    p["oracle_only"] += y_orc and not y_aoj; p["aoj_only"] += y_aoj and not y_orc
    if y_orc and not y_aoj:
        verdict_of_oracle_only[a["verdict"]] += 1
n = sum(cells.values())
out = dict(note="rows|columns: oracle label | AOJ label, 1 = correct; aggregates only",
           n=n, aoj_correct=sum(v for c, v in cells.items() if c.endswith("|1")),
           oracle_correct=sum(v for c, v in cells.items() if c.startswith("1|")),
           cells=dict(cells), agreement=round((cells["0|0"] + cells["1|1"]) / n, 4),
           aoj_verdicts_of_oracle_only=dict(verdict_of_oracle_only),
           by_problem={p: dict(v) for p, v in sorted(by_problem.items())})
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1)
print(json.dumps(out))
