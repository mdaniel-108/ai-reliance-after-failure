r"""Study 2: baseline B2 summary and the second G0 convergence source.

  python -I code/study2_b2_analyse.py

B2: correctness is the AOJ verdict (Accepted) of the extracted program, judged under the AI-labelled AOJ account
(study2_aoj_submit.py all b2); a generation with no program or that did not compile counts as wrong.
Per model, the share of the 39 problem x language cells solved (mean of 3 samples, and at least 1 of 3), by problem.
G0 source (b): pairs between B2 programs Accepted by AOJ and Accepted submissions that are below 0.80 similarity
to every earlier AI block (the same independent set as source (a)); share of pairs at >= 0.80 and >= 0.99.
Aggregate output: results/b2_results.json.
"""
import collections, csv, difflib, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_episode_audit import tok  # noqa: E402
import tlt_pck_difftest as d  # noqa: E402
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import config as cfg  # noqa: E402  (private input locations)

PRIV = cfg.STUDY2_DIR
LABELS = os.path.join(cfg.AUDIT_DIR, "tlt_labels.csv")
OUT = os.path.join(HERE, "..", "results", "b2_results.json")
FENCE = re.compile(r"```([A-Za-z0-9+#]*)[^\n]*\n(.*?)```", re.S)
LANG = {"c": "C", "cpp": "C++", "c++": "C++", "cc": "C++", "cxx": "C++", "java": "Java"}


def main():
    gens = [json.loads(ln) for ln in open(f"{PRIV}/b2/generations.jsonl", encoding="utf-8")]
    sc = {r["key"]: r for r in csv.DictReader(open(f"{PRIV}/b2_scores.csv"))}
    acc = {r["sha"] for r in csv.DictReader(open(f"{PRIV}/aoj_submit_b2.csv")) if r["verdict"] == "AC"}

    def extract(g):
        for tag, body in reversed(FENCE.findall(g["response"])):
            if LANG.get(tag.lower(), g["lang"] if tag == "" else None) == g["lang"] and re.search(r"\bmain\s*\(", body):
                return body
        return None
    cell = collections.defaultdict(list)
    progs = collections.defaultdict(list)
    aborted = collections.Counter()
    correct = with_program = 0
    for g in gens:
        key = f'{g["model"]}|{g["problem"]}|{g["lang"]}|{g["seed"]}'
        body = extract(g) if sc[key]["compiles"] == "1" else None
        c = body is not None and hashlib.sha256(f'{g["problem"]}|{g["lang"]}|{body}'.encode()).hexdigest() in acc
        cell[(g["model"], g["problem"], g["lang"])].append(c)
        if str(g.get("done_reason", "")).startswith("error"):
            aborted[g["model"]] += 1
        if c:
            progs[g["problem"]].append(body)
        correct += c
        with_program += body is not None
    out = dict(generations=len(gens), aborted_by_server=dict(aborted),
               compiled_with_program=with_program, aoj_verdicts=dict(collections.Counter(
                   r["verdict"] for r in csv.DictReader(open(f"{PRIV}/aoj_submit_b2.csv")))),
               correct_generations=correct)
    models = sorted({m for m, _, _ in cell})
    per = {}
    for m in models:
        cs = [v for (mm, _, _), v in cell.items() if mm == m]
        per[m] = dict(cells=len(cs), mean_of_3=round(sum(sum(v) / len(v) for v in cs) / len(cs), 4),
                      at_least_1_of_3=round(sum(any(v) for v in cs) / len(cs), 4),
                      problems_solved_any_language=len({p for (mm, p, _), v in cell.items() if mm == m and any(v)}))
    out["per_model"] = per
    out["problems_solved_by_any_model"] = sorted({p for (_, p, _), v in cell.items() if any(v)})
    # G0 source (b)
    subs = list(csv.DictReader(open(f"{d.PROJ}/submissions.csv", encoding="utf-8-sig")))
    lab = {r["submission_id"]: float(r["best_similarity"]) for r in csv.DictReader(open(LABELS, encoding="utf-8"))}
    indep = collections.defaultdict(list)
    for s in subs:
        if s["verdict"] == "AC" and lab.get(s["submission_id"], 1.0) < 0.80:
            indep[int(s["problem_id"]) - 794].append(tok(open(os.path.join(d.PROJ, s["code_path"]), encoding="utf-8",
                                                              errors="replace").read()))
    sims, probs = [], set()
    for n, P in progs.items():
        for p in P:
            tp = tok(p)
            for a in indep.get(n, []):
                sims.append(difflib.SequenceMatcher(None, tp, a, autojunk=False).ratio()); probs.add(n)
    out["G0_source_b"] = dict(pairs=len(sims), problems=len(probs), usable=len(sims) >= 20 and len(probs) >= 5,
                              share_ge_080=round(sum(x >= 0.80 for x in sims) / len(sims), 4) if sims else None,
                              share_ge_099=round(sum(x >= 0.99 for x in sims) / len(sims), 4) if sims else None,
                              p99=round(sorted(sims)[min(len(sims) - 1, int(0.99 * len(sims)))], 4) if sims else None)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
