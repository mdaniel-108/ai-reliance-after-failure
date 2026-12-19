r"""Study 2: score the logged AI answers on the AOJ judge data of the PC Koshien 2026 final problems (AOJ 4096-4108).

Local step before any submission to AOJ: the public AOJ test data is downloaded and every program runs here.
Nothing is sent to AOJ except the anonymous test-data requests.

  python code/study2_aoj_local.py fetch      # test data -> <WORK_DIR>/aoj_tests (1 request/s)
  python code/study2_aoj_local.py check      # statement samples == AOJ sample cases
  python code/study2_aoj_local.py subs       # every logged submission (judge agreement)
  python code/study2_aoj_local.py answers    # the scorable logged answers
  python code/study2_aoj_local.py compare    # aggregates -> results/aoj_validation.json

Problem n (statement number 1-13) is AOJ 4095 + n; names and sample cases are checked by `check`.
Runs: same toolchain as the frozen oracle (gcc/g++ 11 -O2, OpenJDK 11 -Xss256m, unlimited C/C++ stack), comparator
of the oracle (problem 6: absolute error 1e-3). Two outcomes per program:
  aoj_pass     every AOJ case correct within the AOJ time limit (a case that times out is run up to 3 times, best kept)
  output_pass  every AOJ case correct within a 20 s cap (correctness without the speed limit)
Private per-program outputs in <STUDY2_DIR>/aoj_*.csv; only aggregates are written to the repository.
"""
import collections, csv, json, os, pickle, sys, tempfile, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tlt_pck_oracle2_freeze as F  # noqa: E402  (unlimited stack, inherited by children)
import tlt_pck_difftest as d  # noqa: E402

import config as cfg  # noqa: E402

PRIV = cfg.STUDY2_DIR
TD = os.path.join(cfg.WORK_DIR, "aoj_tests")
AGG = os.path.join(HERE, "..", "results", "aoj_validation.json")
DAT = "https://judgedat.u-aizu.ac.jp/testcases"
API = "https://onlinejudge.u-aizu.ac.jp/api"
UA = {"User-Agent": "research-client"}
CAP = 20.0
AOJ = {n: 4095 + n for n in range(1, 14)}


def get(url, raw=False):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                b = r.read()
            time.sleep(1.0)
            return b if raw else json.loads(b.decode("utf-8"))
        except Exception:
            time.sleep(10 * (k + 1))
    raise RuntimeError(url)


def fetch():
    os.makedirs(TD, exist_ok=True)
    plist = f"{TD}/_problems.json"
    if not os.path.exists(plist):
        allp = get(f"{API}/problems?page=0&size=10000")
        json.dump([p for p in allp if p["id"] in {str(v) for v in AOJ.values()}], open(plist, "w"), indent=1)
    for n, pid in AOJ.items():
        pd = f"{TD}/{n}"
        os.makedirs(pd, exist_ok=True)
        hp = f"{pd}/header.json"
        if not os.path.exists(hp):
            json.dump(get(f"{DAT}/{pid}/header"), open(hp, "w"), indent=1)
        hdr = json.load(open(hp))["headers"]
        for h in hdr:
            for io in ("in", "out"):
                fp = f"{pd}/{h['serial']}.{io}"
                if not os.path.exists(fp):
                    open(fp, "wb").write(get(f"{DAT}/{pid}/{h['serial']}/{io}", raw=True))
        print(f"problem {n} (AOJ {pid}): {len(hdr)} cases", flush=True)


def limits():
    return {int(p["id"]) - 4095: float(p["problemTimeLimit"]) for p in json.load(open(f"{TD}/_problems.json"))}


def cases(n):
    hdr = json.load(open(f"{TD}/{n}/header.json"))["headers"]
    out = []
    for h in hdr:
        s = h["serial"]
        out.append(dict(name=h["name"], input=open(f"{TD}/{n}/{s}.in", encoding="utf-8", errors="replace").read(),
                        expected=open(f"{TD}/{n}/{s}.out", encoding="utf-8", errors="replace").read()))
    return out


def check():
    lim = limits()
    for p in json.load(open(f"{TD}/_problems.json")):
        print(p["id"], p["name"], p["problemTimeLimit"], "s")
    for n in range(1, 14):
        aoj = [c for c in cases(n) if "sample" in c["name"]]
        mine = d.samples(n)
        ok = sum(any(" ".join(a["input"].split()) == " ".join(i.split()) for a in aoj) for i in mine)
        print(f"problem {n}: AOJ {AOJ[n]}, TL {lim[n]} s, {len(cases(n))} cases, statement samples found {ok}/{len(mine)}")


CASES, LIM = {}, {}


def score(job):
    key, src, lang, n = job
    res = dict(key=key, problem=n, compiles=0, cases=len(CASES[n]), aoj_passed=0, output_passed=0, timeouts=0,
               max_time=0.0)
    if not src:
        return res
    with tempfile.TemporaryDirectory() as td:
        cmd = d.build(src, lang, td)
        if not cmd:
            return res
        res["compiles"] = 1
        for c in CASES[n]:
            o = F.run1(cmd, c["input"], CAP)
            right = o[2] == "ok" and F.same(n, o[0], c["expected"])
            best = o[1] if right else CAP
            if right and best > LIM[n]:
                for _ in range(2):
                    o2 = F.run1(cmd, c["input"], CAP)
                    if o2[2] == "ok" and F.same(n, o2[0], c["expected"]):
                        best = min(best, o2[1])
            res["output_passed"] += right
            res["aoj_passed"] += right and best <= LIM[n]
            res["timeouts"] += right and best > LIM[n]
            res["max_time"] = max(res["max_time"], best if right else 0.0)
            if not right and o[2] == "timeout":
                break                      # wrong within 20 s on one case: further cases cannot change the label
    res["max_time"] = round(res["max_time"], 3)
    return res


def run(jobs, path):
    LIM.update(limits())
    for n in range(1, 14):
        CASES[n] = cases(n)
    out, t0 = [], time.time()
    with ThreadPoolExecutor(F.WORKERS) as ex:
        for i, r in enumerate(ex.map(score, jobs), 1):
            out.append(r)
            if i % 25 == 0:
                print(f"scored {i}/{len(jobs)}, {time.time() - t0:.0f} s", flush=True)
    cols = ["key", "problem", "compiles", "cases", "aoj_passed", "output_passed", "timeouts", "max_time"]
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(out)


def main():
    mode = sys.argv[1]
    if mode == "fetch":
        fetch()
    elif mode == "check":
        check()
    elif mode == "subs":
        rows = list(csv.DictReader(open(f"{d.PROJ}/submissions.csv", encoding="utf-8-sig")))
        jobs = [(r["submission_id"], F.src_of(r), r["language"], d.PID[int(r["problem_id"])]) for r in rows]
        run(jobs, f"{PRIV}/aoj_subs.csv")
    elif mode == "answers":
        A = pickle.load(open(f"{PRIV}/answers.pkl", "rb"))
        jobs = [(a["rid"], a["program"], a["lang"], a["problem"]) for a in A if a["scorable"]]
        run(jobs, f"{PRIV}/aoj_answers.csv")
    elif mode == "b2":                         # statement-only baseline programs, same extraction as study2_score.py b2
        import re
        FENCE = re.compile(r"```([A-Za-z0-9+#]*)[^\n]*\n(.*?)```", re.S)
        LANG = {"c": "C", "cpp": "C++", "c++": "C++", "cc": "C++", "cxx": "C++", "java": "Java"}
        jobs = []
        for ln in open(f"{PRIV}/b2/generations.jsonl", encoding="utf-8"):
            g = json.loads(ln)
            prog = ""
            for tag, body in reversed(FENCE.findall(g["response"])):
                if LANG.get(tag.lower(), g["lang"] if tag == "" else None) == g["lang"] and re.search(r"\bmain\s*\(", body):
                    prog = body; break
            jobs.append((f'{g["model"]}|{g["problem"]}|{g["lang"]}|{g["seed"]}', prog, g["lang"], g["problem"]))
        run(jobs, f"{PRIV}/aoj_b2.csv")
    elif mode == "compare":
        compare()


def table(pairs):
    t = collections.Counter(pairs)
    return {f"{a}|{b}": t[(a, b)] for a in (0, 1) for b in (0, 1)}


def compare():
    res = {"note": "rows|columns: first label | second label, 1 = correct"}
    lab = lambda r, k: int(int(r["compiles"]) == 1 and int(r[k]) == int(r["cases"]))
    if os.path.exists(f"{PRIV}/aoj_subs.csv"):
        sub = {r["submission_id"]: r for r in csv.DictReader(open(f"{d.PROJ}/submissions.csv", encoding="utf-8-sig"))}
        aoj = list(csv.DictReader(open(f"{PRIV}/aoj_subs.csv")))
        ac = lambda k: int(sub[k]["verdict"] == "AC")
        res["submissions"] = dict(
            n=len(aoj), verdicts=dict(collections.Counter(sub[r["key"]]["verdict"] for r in aoj)),
            judge_AC_vs_aoj_pass=table((ac(r["key"]), lab(r, "aoj_passed")) for r in aoj),
            judge_AC_vs_output_pass=table((ac(r["key"]), lab(r, "output_passed")) for r in aoj),
            by_verdict={v: dict(n=sum(1 for r in aoj if sub[r["key"]]["verdict"] == v),
                                aoj_pass=sum(lab(r, "aoj_passed") for r in aoj if sub[r["key"]]["verdict"] == v),
                                output_pass=sum(lab(r, "output_passed") for r in aoj if sub[r["key"]]["verdict"] == v))
                        for v in sorted({s["verdict"] for s in sub.values()})})
    if os.path.exists(f"{PRIV}/aoj_answers.csv"):
        orc = {r["key"]: r for r in csv.DictReader(open(f"{PRIV}/answers_scores.csv"))}
        okc = lambda r: int(int(r["compiles"]) == 1 and all(int(r[f"{k}_passed"]) == int(r[f"{k}_n"])
                                                              for k in ("sample", "random", "edge", "large")))
        aoj = list(csv.DictReader(open(f"{PRIV}/aoj_answers.csv")))
        res["answers"] = dict(
            n=len(aoj), compiles=sum(int(r["compiles"]) for r in aoj),
            oracle_correct=sum(okc(orc[r["key"]]) for r in aoj),
            aoj_pass=sum(lab(r, "aoj_passed") for r in aoj), output_pass=sum(lab(r, "output_passed") for r in aoj),
            oracle_vs_aoj_pass=table((okc(orc[r["key"]]), lab(r, "aoj_passed")) for r in aoj),
            oracle_vs_output_pass=table((okc(orc[r["key"]]), lab(r, "output_passed")) for r in aoj),
            by_problem={n: dict(n=sum(1 for r in aoj if int(r["problem"]) == n),
                                oracle=sum(okc(orc[r["key"]]) for r in aoj if int(r["problem"]) == n),
                                aoj=sum(lab(r, "aoj_passed") for r in aoj if int(r["problem"]) == n))
                        for n in range(1, 14)})
    json.dump(res, open(AGG, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
