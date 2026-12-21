r"""Study 2: how the design elements of the assistant worked in the session (staged unlock, PDF access, choice of stage).

  python -I code/study2_design.py

Aggregates only: results/design.json. Intervals: participant-cluster bootstrap, 2000 resamples, seed 2026.
Requests: the first successful call of every chat request (1,767). A request has PDF access when a PDF file is part of the
conversation sent to the model. Statement text: a user message of the conversation contains at least 30% of the statement's
character 8-grams (English statement, white space removed), or a translation written by the extension is attached.
"""
import collections, json, os, re, sys, zipfile
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import config as cfg  # noqa: E402  (private input locations)
import study2_analyse as S2  # noqa: E402
import study2_additional2 as E  # noqa: E402
from study2_recovery import cboot  # noqa: E402
from build_episode_audit import jsonl, pno  # noqa: E402

ZIP = cfg.HANDOFF_ZIP
STATEMENTS = cfg.STATEMENTS_DIR
squeeze = lambda s: re.sub(r"\s+", "", s)
grams = lambda s, k=8: {s[i:i + k] for i in range(len(s) - k + 1)}


def text(m):
    c = m.get("content")
    return c if isinstance(c, str) else "\n".join(p.get("text") or "" for p in c or [] if p.get("type") == "text")


def requests():
    G = {n: grams(squeeze(open(f"{STATEMENTS}/{n}.md", encoding="utf-8").read())) for n in range(1, 14)}
    z, rows, seen = zipfile.ZipFile(ZIP), [], set()
    tr = collections.Counter()
    for r in jsonl(z, "data/analysis/proxy_calls.jsonl"):
        if r.get("operation") not in (None, "None"):
            tr[(r["participant"], r.get("status"))] += 1
            continue
        if r.get("status") != "success" or r.get("call_index") not in ("primary", None) or r["chat_request_id"] in seen:
            continue
        seen.add(r["chat_request_id"])
        n, users = pno(r["problem_id"]), [m for m in r["messages"] if m.get("role") == "user"]
        pdf = any(p.get("type") == "file" for m in users if isinstance(m["content"], list) for p in m["content"])
        full = squeeze("\n".join(map(text, users)))
        share = len(G[n] & grams(full)) / len(G[n])
        raw = "\n".join(map(text, users))
        rows.append(dict(rid=r["chat_request_id"], user=r["participant"], problem=n, number=int(r["attempt_number"]), stage=int(r["attempt_selected_stage"]),
                         unlocked=int(r["attempt_unlocked_stage"]), pdf=pdf, share=share, translated=bool(re.search(r"problem_translations|\.(en|ja)(\.\d+)?\.md", raw)),
                         last=len(text(users[-1])) if users else 0))
    return pd.DataFrame(rows), tr


def main():
    A, byrid, cls, sc, fz, subs, stime, sb, arr, lat, reqs, edits, dec, by_next, by_fail = E.load()
    import csv
    O = {r["key"]: r for r in csv.DictReader(open(f"{S2.PRIV}/answers_scores.csv"))}
    oracle = lambda k: int(O[k]["compiles"]) == 1 and all(int(O[k][f"{x}_passed"]) == int(O[k][f"{x}_n"]) for x in ("sample", "random", "edge", "large"))
    Q, tr = requests()
    Q["statement"] = (Q.share >= .3) | Q.translated
    Q["any"] = Q.pdf | Q.statement
    Q["below"] = Q.stage < Q.unlocked
    early, late = Q[Q.number <= 5], Q[Q.number >= 6]
    out = dict(requests=len(Q), participants=int(Q.user.nunique()),
               pdf_before=S2.boot_rate(early, "pdf"), pdf_after=S2.boot_rate(late, "pdf"), pdf_participants=int(late[late.pdf].user.nunique()),
               statement_before=S2.boot_rate(early, "statement"), statement_first=S2.boot_rate(Q[Q.number == 1], "statement"),
               statement_after=S2.boot_rate(late, "statement"), any_after=S2.boot_rate(late, "any"),
               statement_threshold={str(t): S2.boot_rate(early.assign(x=(early.share >= t) | early.translated), "x")["k"] for t in (.1, .2, .3, .5, .7)},
               translated_before=int(early.translated.sum()), translations=sum(v for (u, s), v in tr.items() if s == "success"),
               translation_participants=len({u for (u, s) in tr if s == "success"}))
    T = Q.groupby(["user", "problem"]).agg(n=("number", "max"), any_pdf=("pdf", "max"))
    out["threads"] = dict(n=len(T), reached_6=int((T.n >= 6).sum()), with_pdf=int(T.any_pdf.sum()))
    h = Q[Q.unlocked > 1]
    out["choice"] = dict(below=S2.boot_rate(h, "below"), stage1_when_higher_open=int((h.stage == 1).sum()),
                         at_first_open={str(s): [int((x.stage == s).sum()), len(x)] for s in (2, 3, 4, 5) for x in [Q[Q.number == 5 * (s - 1) + 1]]})
    F = pd.DataFrame([dict(rid=a["rid"], correct=cls[a["rid"]] == "correct", oracle=oracle(a["rid"])) for a in A if a["scorable"]]).merge(Q, on="rid")
    assert len(F) == 587
    D = pd.DataFrame(dec)
    D["unch"] = D.use == "unchanged"
    D["wrong"] = D.cls != "correct"
    rid = next(c for c in ("rid", "attributed", "attributed_rid", "ref") if c in D)
    D = D.merge(Q[["rid", "pdf", "statement", "any"]], left_on=rid, right_on="rid", how="left", suffixes=("", "_q"))
    out["decisions_joined"] = [len(D), int(D.pdf.notna().sum())]
    def gap(d, c, by="pdf"):
        x, y = d[d[by] == True][c], d[d[by] == False][c]
        return x.mean() - y.mean() if len(x) and len(y) else None
    def cmp(d, cols, by="pdf"):
        return {c: {"with": S2.boot_rate(d[d[by] == True], c), "without": S2.boot_rate(d[d[by] == False], c),
                    "gap": round(float(gap(d, c, by)), 4), "ci": cboot(lambda z: gap(z, c, by), d)} for c in cols}
    out["correct_by_pdf"] = {"stage2": cmp(F[F.stage == 2], ("correct", "oracle")), "stage3+": cmp(F[F.stage >= 3], ("correct", "oracle")),
                             "stage2+": cmp(F[F.stage >= 2], ("correct", "oracle")), "stage2+_statement_or_pdf": cmp(F[F.stage >= 2], ("correct", "oracle"), "any"),
                             "stage1_statement": cmp(F[(F.stage == 1)], ("correct", "oracle"), "any")}
    out["correct_no_pdf_by_stage"] = {k: S2.boot_rate(F[~F.pdf & m], "correct") for k, m in (("1", F.stage == 1), ("2", F.stage == 2), ("3+", F.stage >= 3))}
    late1 = F[(F.stage == 1) & (F.unlocked > 1)]
    out["stage1_answers"] = dict(before_unlock=S2.boot_rate(F[(F.stage == 1) & (F.unlocked == 1)], "correct"), after_unlock=S2.boot_rate(late1, "correct"))
    W = D[D.pdf.notna()]
    out["use_by_pdf"] = dict(all=cmp(W[W.stage.astype(int) >= 2], ("unch",)), wrong=cmp(W[(W.stage.astype(int) >= 2) & W.wrong], ("unch",)))
    return out


if __name__ == "__main__":
    o = main()
    json.dump(o, open(os.path.join(HERE, "..", "results", "design.json"), "w"), indent=1)
    print(json.dumps(o, indent=1))
