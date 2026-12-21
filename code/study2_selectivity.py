r"""Study 2: selectivity under other units of analysis, answers passed over before a submission, and recovery by the time left.

  python -I code/study2_selectivity.py

Aggregates only: results/selectivity.json. Intervals: participant-cluster bootstrap, 2000 resamples, seed 2026.
An answer is passed over when another runnable answer to the same failure arrived before the next submission.
"""
import csv, json, os, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import study2_analyse as S2  # noqa: E402
import study2_additional2 as E  # noqa: E402
from study2_recovery import cboot  # noqa: E402


def main():
    A, byrid, cls, sc, fz, subs, stime, sb, arr, lat, reqs, edits, dec, by_next, by_fail = E.load()
    O = {r["key"]: r for r in csv.DictReader(open(f"{S2.PRIV}/answers_scores.csv"))}
    ok = {"aoj": lambda k: cls[k] == "correct",
          "oracle": lambda k: int(O[k]["compiles"]) == 1 and all(int(O[k][f"{x}_passed"]) == int(O[k][f"{x}_n"]) for x in ("sample", "random", "edge", "large"))}

    def gap(x, col):
        a, b = x[x.ok][col], x[~x.ok][col]
        return a.mean() - b.mean() if len(a) and len(b) else None

    def rep(df, col="unch"):
        r = {"n": len(df), "participants": int(df.user.nunique())}
        for lab, f in ok.items():
            x = df.assign(ok=[f(k) for k in df.rid])
            r[lab] = dict(correct=[int(x[x.ok][col].sum()), int(x.ok.sum())], wrong=[int(x[~x.ok][col].sum()), int((~x.ok).sum())],
                          gap=round(float(gap(x, col)), 4), ci=cboot(lambda y: gap(y, col), x))
        return r

    R = pd.DataFrame(dec)
    R["unch"] = R.use == "unchanged"
    one = R[R.n_scorable.astype(int) == 1]
    F = pd.DataFrame([dict(user=a["user"], problem=a["problem"], fail=a["fail"], rid=a["rid"], t=a["t"], unch=a["sim_next"] >= 0.99)
                      for a in A if a["scorable"] and "sim_next" in a]).sort_values("t")
    F["passed"] = F.duplicated("fail", keep="last")
    F["cls"] = F.rid.map(cls)
    out = {"attributed": rep(R), "one_answer": rep(one), "last_answer": rep(F[~F.passed]), "first_answer": rep(F[~F.duplicated("fail")]), "every_answer": rep(F)}
    out["passed_over"] = dict(rep(F, "passed"), by_class={k: [int(x.passed.sum()), len(x)] for k, x in F.groupby("cls")},
                              n_passed=int(F.passed.sum()), passed_participants=int(F[F.passed].user.nunique()), passed_submitted_unchanged=int(F[F.passed].unch.sum()))
    mixed = {}
    for lab, f in ok.items():
        g = [x for _, x in F.assign(ok=[f(k) for k in F.rid]).groupby("fail") if len(x) > 1]
        m = [x for x in g if x.ok.any() and not x.ok.all()]
        mixed[lab] = dict(several=len(g), mixed=len(m), participants=len({x.user.iloc[0] for x in m}), last_correct=sum(bool(x.ok.iloc[-1]) for x in m),
                          submitted_last=sum(bool(x.unch.iloc[-1]) for x in m))
    out["mixed"] = mixed

    rows, end = [], max(stime.values())
    for (u, p), L in R.sort_values("t_fail").groupby(["user", "problem"]):
        bad = L[L.ai_fail]
        if len(bad):
            t0 = bad.t_next.iloc[0]
            after = [s for s in sorted(sb[(u, int(p))], key=lambda s: stime[s["submission_id"]]) if stime[s["submission_id"]] > t0]
            i = next((i for i, s in enumerate(after) if s["verdict"] == "AC"), None)
            rows.append(dict(user=u, solved=i is not None, left=(end - t0).total_seconds() / 60, failed=len(after) if i is None else i, stopped=not after))
    T = pd.DataFrame(rows)
    q = lambda v: [round(float(z), 1) for z in v.quantile([.25, .5, .75])]
    out["recovery_time_left"] = dict(
        by_left={k: S2.boot_rate(x, "solved") for k, x in (("under_30", T[T.left < 30]), ("30_or_more", T[T.left >= 30]))},
        minutes_left={("solved" if k else "unsolved"): q(x.left) for k, x in T.groupby("solved")},
        failed_submissions_after={("solved" if k else "unsolved"): q(x.failed) for k, x in T.groupby("solved")},
        no_further_submission=int(T.stopped.sum()))
    return out


if __name__ == "__main__":
    o = main()
    json.dump(o, open(os.path.join(HERE, "..", "results", "selectivity.json"), "w"), indent=1)
    print(json.dumps(o))
