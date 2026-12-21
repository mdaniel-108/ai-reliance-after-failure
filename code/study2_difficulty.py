r"""Study 2: reliance by problem difficulty (organizers' ratings), and test cases gained or lost by wrong answers.

  python -I code/study2_difficulty.py

Aggregates only: results/difficulty.json. Intervals: participant-cluster bootstrap, 2000 resamples, seed 2026.
Difficulty: the ratings for thinking and for implementation published by the contest organizers in the editorial of the
final (https://pckoshien.u-aizu.ac.jp/files/editorial_2026_final.pdf, page 4); a filled star is 1 and an open star 0.5.
"""
import csv, json, os, sys
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import study2_analyse as S2  # noqa: E402
import study2_additional2 as E  # noqa: E402

POINTS = dict(zip(range(1, 14), (1, 2, 3, 4, 6, 6, 10, 10, 10, 11, 11, 13, 13)))
THINK = dict(zip(range(1, 14), (1, 1.5, 2, 1.5, 2, 3, 2.5, 3, 3.5, 3.5, 3.5, 4, 4)))
IMPL = dict(zip(range(1, 14), (.5, 1.5, 1.5, 2, 2, 2, 2.5, 2.5, 2.5, 3, 3, 3.5, 4)))
LEVEL = lambda p: "low" if THINK[p] <= 2 else ("medium" if THINK[p] <= 3 else "high")
B = 2000


def rho_ci(df, col, x):
    """Spearman correlation between the rating of a problem and its rate, with a participant-cluster interval."""
    r = lambda d: (lambda m: spearmanr([x[p] for p in m.index], m.values)[0])(d.groupby("problem")[col].mean())
    g = {u: d for u, d in df.groupby("user")}
    us, rng = sorted(g), np.random.default_rng(2026)
    v = [r(pd.concat([g[u] for u in rng.choice(us, len(us))])) for _ in range(B)]
    return dict(rho=round(float(r(df)), 2), ci=[round(float(q), 2) for q in np.nanpercentile(v, [2.5, 97.5])])


def main():
    A, byrid, cls, sc, fz, subs, stime, sb, arr, lat, reqs, edits, dec, by_next, by_fail = E.load()
    O = {r["key"]: r for r in csv.DictReader(open(f"{S2.PRIV}/answers_scores.csv"))}
    oracle = lambda k: int(O[k]["compiles"]) == 1 and all(int(O[k][f"{x}_passed"]) == int(O[k][f"{x}_n"]) for x in ("sample", "random", "edge", "large"))
    R = pd.DataFrame(dec)
    R["problem"] = R.problem.astype(int)
    R["unch"], R["wrong"] = R.use == "unchanged", R.cls != "correct"
    R["over"] = (R.use != "not_used") & R.wrong & (R.next_verdict != "AC")
    F = pd.DataFrame([dict(user=a["user"], problem=int(a["problem"]), rid=a["rid"], fail=a["fail"], correct=cls[a["rid"]] == "correct",
                           oracle=oracle(a["rid"]), exposed=cls[a["rid"]] == "wrong_detectable") for a in A if a["scorable"]])
    for d in (R, F):
        d["level"] = d.problem.map(LEVEL)
    out = dict(ratings={str(p): dict(points=POINTS[p], thinking=THINK[p], implementation=IMPL[p], level=LEVEL(p)) for p in POINTS},
               n=[len(R), int(R.over.sum()), len(F), int(F.correct.sum())])
    out["by_level"] = {k: dict(problems=sorted(p for p in POINTS if LEVEL(p) == k), correct=S2.boot_rate(F[F.level == k], "correct"),
                               correct_oracle=S2.boot_rate(F[F.level == k], "oracle"), unchanged=S2.boot_rate(R[R.level == k], "unch"),
                               unchanged_wrong=S2.boot_rate(R[(R.level == k) & R.wrong], "unch"), over_reliance=S2.boot_rate(R[R.level == k], "over"))
                       for k in ("low", "medium", "high")}
    out["spearman"] = {n: {k: rho_ci(d, c, x) for k, d, c in (("correct", F, "correct"), ("correct_oracle", F, "oracle"), ("unchanged", R, "unch"), ("over_reliance", R, "over"))}
                       for n, x in (("thinking", THINK), ("implementation", IMPL), ("points", POINTS))}
    from study2_recovery import cboot
    def gap(d, col, hi, lo):
        x, y = d[d.level == hi][col], d[d.level == lo][col]
        return x.mean() - y.mean() if len(x) and len(y) else None
    out["differences"] = {f"{n}_{hi}_minus_{lo}": dict(gap=round(float(gap(d, c, hi, lo)), 4), ci=cboot(lambda z: gap(z, c, hi, lo), d))
                          for n, d, c in (("unchanged", R, "unch"), ("unchanged_wrong", R[R.wrong], "unch"), ("over_reliance", R, "over"), ("correct", F, "correct"), ("correct_oracle", F, "oracle"))
                          for hi, lo in (("high", "low"), ("medium", "low"), ("high", "medium"))}
    # within participants with decisions at both the low and the high level
    w = R[R.level != "medium"].groupby(["user", "level"]).unch.mean().unstack().dropna()
    out["within"] = dict(participants=len(w), low=round(float(w.low.mean()), 4), high=round(float(w.high.mean()), 4), higher_at_high=int((w.high > w.low).sum()),
                         lower_at_high=int((w.high < w.low).sum()), equal=int((w.high == w.low).sum()))
    out["by_problem"] = {str(p): dict(correct=[int(F[F.problem == p].correct.sum()), int((F.problem == p).sum())],
                                      wrong_exposed_by_samples=[int(F[F.problem == p].exposed.sum()), int((~F[F.problem == p].correct).sum())],
                                      unchanged=[int(R[R.problem == p].unch.sum()), int((R.problem == p).sum())], over_reliance=int(R[R.problem == p].over.sum())) for p in POINTS}

    # test cases passed by the failed program, and by the wrong answer or the submission that followed
    # (study2_case_vectors.py: every case of the problem, correct output within AOJ's time limit)
    V = json.load(open(f"{S2.PRIV}/case_vectors.json"))
    def change(rows):
        d = pd.DataFrame([dict(user=u, a=a.count("1"), b=b.count("1"), n=len(a), up=sum(x + y == "01" for x, y in zip(a, b)),
                               down=sum(x + y == "10" for x, y in zip(a, b))) for u, a, b in rows])
        rate = lambda v: S2.boot_rate(d.assign(x=v), "x")
        pool = lambda num, den: dict(k=int(d[num].sum()), n=int(den(d).sum()), rate=round(float(d[num].sum() / den(d).sum()), 4),
                                     ci=cboot(lambda z: z[num].sum() / den(z).sum() if den(z).sum() else None, d))
        return dict(n=len(d), improvement=rate(d.b > d.a), no_change=rate(d.b == d.a), regression=rate(d.b < d.a),
                    gained_only=rate((d.up > 0) & (d.down == 0)), lost_only=rate((d.up == 0) & (d.down > 0)),
                    gained_and_lost=rate((d.up > 0) & (d.down > 0)), identical=rate((d.up == 0) & (d.down == 0)), any_lost=rate(d.down > 0),
                    cases_failed_now_passed=pool("up", lambda z: z.n - z.a), cases_passed_now_failed=pool("down", lambda z: z.a),
                    median_before=round(float((d.a / d.n).median()), 3), median_after=round(float((d.b / d.n).median()), 3))
    X = R[R.unch & R.wrong]
    ch = lambda d: change([(x.user, V["subs"][x.fail], V["subs"][x.next]) for x in d.itertuples()])
    acc = {k: v for k, v in V["subs"].items() if k in fz and int(fz[k]["aoj_verdict_passed"])}
    out["progress"] = dict(unchanged_wrong=ch(X), by_class={k: ch(d) for k, d in X.groupby("cls")}, by_stage={k: ch(d) for k, d in X.groupby("stage3")},
                           by_level={k: ch(d) for k, d in X.groupby("level")},
                           all_wrong_answers=change([(a.user, V["subs"][a.fail], V["answers"][a.rid]) for a in F[~F.correct].itertuples()]),
                           check=dict(accepted_submissions=len(acc), accepted_passing_all=sum("0" not in v for v in acc.values()),
                                      correct_answers=int(F.correct.sum()), correct_passing_all=sum("0" not in V["answers"][a.rid] for a in F[F.correct].itertuples()),
                                      wrong_answers_passing_all=sum("0" not in V["answers"][a.rid] for a in F[~F.correct].itertuples())))
    return out


if __name__ == "__main__":
    o = main()
    json.dump(o, open(os.path.join(HERE, "..", "results", "difficulty.json"), "w"), indent=1)
    print(json.dumps(o))
