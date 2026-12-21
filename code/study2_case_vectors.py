r"""Study 2: result of every AOJ test case for the failed programs, the assistant's answers and the next submissions.

  python -I code/study2_case_vectors.py

Local runs only. Every program runs on every case of its problem, also after a case that times out (study2_aoj_local.py
stops there). A case is passed when the output is correct within AOJ's time limit; a run that finishes between 1 and 1.5
times the limit is repeated up to twice and the best time counts. Same toolchain and comparator as study2_aoj_local.py.
Private output: case_vectors.json in STUDY2_DIR ({"subs": {submission_id: "0110..."}, "answers": {rid: "0110..."}}).
"""
import csv, hashlib, json, os, pickle, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import study2_aoj_local as L  # noqa: E402

F, d = L.F, L.d
OUT, TMP = f"{L.PRIV}/case_vectors.json", f"{L.PRIV}/case_vectors_progress.jsonl"
WORKERS = 5
LIM = L.limits()
CASES = {n: L.cases(n) for n in range(1, 14)}


def vector(job):
    h, src, lang, n = job
    v = []
    with tempfile.TemporaryDirectory() as td:
        cmd = d.build(src, lang, td) if src else None
        if not cmd:
            return h, "0" * len(CASES[n]), False
        for c in CASES[n]:
            ok = False
            for _ in range(3):
                o = F.run1(cmd, c["input"], 1.5 * LIM[n])
                if o[2] != "ok" or not F.same(n, o[0], c["expected"]):
                    break
                if o[1] <= LIM[n]:
                    ok = True
                    break
            v.append("1" if ok else "0")
    return h, "".join(v), True


def main():
    A = [a for a in pickle.load(open(f"{L.PRIV}/answers.pkl", "rb")) if a["scorable"]]
    dec = list(csv.DictReader(open(f"{L.PRIV}/decisions.csv", encoding="utf-8")))
    rows = {r["submission_id"]: r for r in csv.DictReader(open(f"{d.PROJ}/submissions.csv", encoding="utf-8-sig"))}
    need = {a["fail"] for a in A} | {x[c] for x in dec for c in ("fail", "next") if c in x and x[c] in rows}
    sub = {s: (F.src_of(rows[s]), rows[s]["language"], d.PID[int(rows[s]["problem_id"])]) for s in need}
    ans = {a["rid"]: (a["program"], a["lang"], int(a["problem"])) for a in A}
    key = lambda t: hashlib.sha256(f"{t[2]}|{t[1]}|{t[0]}".encode()).hexdigest()
    jobs = {key(t): t for t in list(sub.values()) + list(ans.values())}
    done = {}
    if os.path.exists(TMP):
        done = {r[0]: r[1:] for r in map(json.loads, open(TMP))}
    todo = [(h, *t) for h, t in jobs.items() if h not in done]
    print(f"{len(sub)} submissions, {len(ans)} answers, {len(jobs)} distinct programs, {len(todo)} to run", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(WORKERS) as ex, open(TMP, "a") as fh:
        for i, r in enumerate(ex.map(vector, todo), 1):
            done[r[0]] = r[1:]
            fh.write(json.dumps(r) + "\n"); fh.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)}, {time.time() - t0:.0f} s", flush=True)
    json.dump(dict(subs={s: done[key(t)][0] for s, t in sub.items()}, answers={k: done[key(t)][0] for k, t in ans.items()}), open(OUT, "w"))
    print("written", flush=True)


if __name__ == "__main__":
    main()
