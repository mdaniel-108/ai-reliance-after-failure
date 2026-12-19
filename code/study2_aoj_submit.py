r"""Study 2: judge the scorable AI answers on AOJ (problems 4096-4108) under a dedicated AI-labelled account.

The account id and password are asked at run time and are never stored or written anywhere. Each distinct program (same problem, language and source) is submitted once, one at a time: the next
submission is sent only after the previous verdict is final. Resumable.

The script asks for the AOJ id and password; the password is not shown or stored:
  python code/study2_aoj_submit.py one
  python code/study2_aoj_submit.py count         # counts only, sends nothing
  python code/study2_aoj_submit.py one           # submits a single program, to confirm the API fields
  python code/study2_aoj_submit.py all           # the rest
  python code/study2_aoj_submit.py all b2        # statement-only baseline programs that compile (aoj_submit_b2.csv)

Private outputs: <STUDY2_DIR>/aoj_submit.csv (program hash, problem, language, judge id, status, verdict). The
verdicts are copied to every answer with the same program by study2_aoj_labels.py.
"""
import csv, getpass, hashlib, http.cookiejar, json, os, pickle, re, sys, time, urllib.error, urllib.request

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import config as cfg  # noqa: E402

PRIV = cfg.STUDY2_DIR
SET = sys.argv[2] if len(sys.argv) > 2 else "answers"
OUT = f"{PRIV}/aoj_submit.csv" if SET == "answers" else f"{PRIV}/aoj_submit_b2.csv"
API = "https://onlinejudge.u-aizu.ac.jp/api"
LANG = {"C": "C", "C++": "C++17", "Java": "JAVA"}
STATUS = {0: "CE", 1: "WA", 2: "TLE", 3: "MLE", 4: "AC", 5: "WJ", 6: "OLE", 7: "RE", 8: "PE", 9: "RUNNING"}
PAUSE = 5.0          # seconds between verdict checks
GAP = 10.0           # seconds between a verdict and the next submission
COLS = ["sha", "problem", "lang", "aoj_problem", "judge_id", "status", "verdict", "cpu_time", "accuracy", "submitted_at"]

jar = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    with opener.open(req, timeout=60) as r:
        t = r.read().decode("utf-8")
    return json.loads(t) if t else None


def b2_programs():
    """Baseline B2: the program extracted as in study2_score.py b2, for every generation that compiled there."""
    fence = re.compile(r"```([A-Za-z0-9+#]*)[^\n]*\n(.*?)```", re.S)
    tags = {"c": "C", "cpp": "C++", "c++": "C++", "cc": "C++", "cxx": "C++", "java": "Java"}
    ok = {r["key"] for r in csv.DictReader(open(f"{PRIV}/b2_scores.csv")) if r["compiles"] == "1"}
    out = []
    for ln in open(f"{PRIV}/b2/generations.jsonl", encoding="utf-8"):
        g = json.loads(ln)
        if f'{g["model"]}|{g["problem"]}|{g["lang"]}|{g["seed"]}' not in ok:
            continue
        for tag, body in reversed(fence.findall(g["response"])):
            if tags.get(tag.lower(), g["lang"] if tag == "" else None) == g["lang"] and re.search(r"\bmain\s*\(", body):
                out.append(dict(problem=g["problem"], lang=g["lang"], program=body, scorable=True)); break
    return out


def programs():
    A = pickle.load(open(f"{PRIV}/answers.pkl", "rb")) if SET == "answers" else b2_programs()
    seen = {}
    for a in A:
        if not a["scorable"]:
            continue
        sha = hashlib.sha256(f'{a["problem"]}|{a["lang"]}|{a["program"]}'.encode()).hexdigest()
        seen.setdefault(sha, a)
    return seen


def aoj_source(a):
    """AOJ compiles Java as class Main: rename the public class (not a method named like it). Other code unchanged."""
    src = a["program"]
    if a["lang"] != "Java":
        return src
    m = re.search(r"public\s+(?:final\s+)?class\s+(\w+)", src)
    if m and m.group(1) != "Main":
        src = re.sub(rf"(?<!void )\b{re.escape(m.group(1))}\b", "Main", src)
    if SUPPRESS:
        # AOJ reports javac's "unchecked"/"deprecation" notes as a compile error; silence the notes only.
        src = re.sub(r"(?m)^(\s*)(public\s+(?:final\s+)?class\s+Main\b)",
                     r'\1@SuppressWarnings({"unchecked", "rawtypes", "deprecation"})\n\1\2', src, count=1)
    return src


SUPPRESS = os.environ.get("AOJ_JAVA_SUPPRESS", "1") == "1"   # first pass (all programs) ran without it


def done():
    return {r["sha"]: r for r in csv.DictReader(open(OUT))} if os.path.exists(OUT) else {}


def wait(user, before):
    """Poll the account's recent records until a new submission has a final status."""
    while True:
        time.sleep(PAUSE)
        recs = call("GET", f"/submission_records/users/{user}?page=0&size=5") or []
        new = [r for r in recs if r["judgeId"] not in before]
        if new and new[0]["status"] in STATUS and STATUS[new[0]["status"]] not in ("WJ", "RUNNING"):
            return new[0]


def main():
    mode = sys.argv[1]
    P, D = programs(), done()
    todo = [(s, a) for s, a in P.items() if s not in D]
    print(f"distinct programs {len(P)}, already judged {len(D)}, to submit {len(todo)}")
    if mode == "count":
        return
    user = os.environ.get("AOJ_USER") or input("AOJ id: ").strip()
    pw = os.environ.get("AOJ_PASSWORD") or getpass.getpass("AOJ password: ")
    def login():
        try:
            call("POST", "/session", {"id": user, "password": pw})
        except urllib.error.HTTPError as e:
            sys.exit(f"AOJ login refused (HTTP {e.code}): {e.read().decode('utf-8', 'replace')}")

    def retry(fn):
        """AOJ refusals (rate limit, expired session, network): report, wait, log in again, retry; stop after 6."""
        for k in range(6):
            try:
                return fn()
            except urllib.error.HTTPError as e:
                print(f"  AOJ refused (HTTP {e.code}): {e.read().decode('utf-8', 'replace')[:300]}", flush=True)
            except (urllib.error.URLError, TimeoutError, OSError) as e:
                print(f"  network error: {e}", flush=True)
            time.sleep(60 * (k + 1))
            login()
        sys.exit("stopped after repeated refusals; run the same command again later to resume")

    login()
    recent = lambda: call("GET", f"/submission_records/users/{user}?page=0&size=5") or []
    new_file = not os.path.exists(OUT)
    with open(OUT, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        if new_file:
            w.writeheader()
        for i, (s, a) in enumerate(todo[:1] if mode == "one" else todo, 1):
            before = {r["judgeId"] for r in retry(recent)}
            pid = str(4095 + a["problem"])
            body = {"problemId": pid, "language": LANG[a["lang"]], "sourceCode": aoj_source(a)}
            retry(lambda: call("POST", "/submissions", body))
            r = retry(lambda: wait(user, before))
            time.sleep(GAP)
            w.writerow(dict(sha=s, problem=a["problem"], lang=a["lang"], aoj_problem=pid, judge_id=r["judgeId"],
                            status=r["status"], verdict=STATUS[r["status"]], cpu_time=r.get("cpuTime"), accuracy=r.get("accuracy"),
                            submitted_at=r.get("submissionDate")))
            fh.flush()
            print(f"{i}/{len(todo)}", pid, STATUS[r["status"]], r.get("accuracy"), flush=True)
            if mode == "one":
                print(json.dumps(r, indent=1))      # check the record fields before running `all`


if __name__ == "__main__":
    main()
