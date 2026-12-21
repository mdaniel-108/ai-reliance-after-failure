r"""Study 2: selectivity within stages, the warning without problems 10 and 11, and correctness by stage as predicted shares.

  python -I code/study2_stage_adjusted.py

Aggregates only: results/stage_adjusted.json. Rates: participant-cluster bootstrap, 2000 resamples, seed 2026.
Stage-adjusted difference: the within-stage differences, weighted by the number of answers (or decisions) at each stage.
"""
import csv, json, os, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.argv = sys.argv[:1] + ["--no-bayes"]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import study2_analyse as S2  # noqa: E402
import study2_additional2 as E  # noqa: E402
from study2_recovery import cboot  # noqa: E402

STAGES = ("1", "2", "3+")


class Tables(Exception):
    pass


def tables():
    """The per-answer table that study2_analyse builds, without writing any of its outputs."""
    real, rq4, cap = S2.pickle, S2.rq4, {}
    S2.pickle = types.SimpleNamespace(load=real.load, dump=lambda *a, **k: None)
    S2.open = lambda f, mode="r", *a, **k: open(os.devnull if "w" in mode else f, mode, *a, **k)  # keep rq4_flags.pkl

    def grab(D, A, sub, src):
        cap.update(D=D, A=A, sub=sub, src=src)
        raise Tables
    S2.rq4 = grab
    try:
        S2.main()
    except Tables:
        pass
    S2.rq4 = rq4
    return cap["D"], cap["A"], cap["sub"], cap["src"]


def difference(x, by, col):
    a, b = x[x[by]][col], x[~x[by]][col]
    return float(a.mean() - b.mean()) if len(a) and len(b) else None


def adjusted(x, by, col):
    g = [(len(y), difference(y, by, col)) for _, y in x.groupby("stage")]
    g = [z for z in g if z[1] is not None]
    return sum(n * v for n, v in g) / sum(n for n, _ in g) if g else None


def by_stage(x, by, col):
    out = {}
    for s in STAGES:
        y = x[x.stage == s]
        out[s] = dict(yes=[int(y[y[by]][col].sum()), int(y[by].sum())], no=[int(y[~y[by]][col].sum()), int((~y[by]).sum())],
                      difference=round(difference(y, by, col), 4), ci=cboot(lambda z: difference(z, by, col), y))
    out["pooled"] = dict(difference=round(difference(x, by, col), 4), ci=cboot(lambda z: difference(z, by, col), x))
    out["stage_adjusted"] = dict(difference=round(adjusted(x, by, col), 4), ci=cboot(lambda z: adjusted(z, by, col), x))
    return out


def selection(oracle):
    A, byrid, cls, *_, dec, by_next, by_fail = E.load()
    R = pd.DataFrame(dec)
    R["unchanged"], R["stage"] = R.use == "unchanged", [S2.stage3(byrid[k]["stage"]) for k in R.rid]
    F = pd.DataFrame([dict(user=a["user"], problem=a["problem"], fail=a["fail"], rid=a["rid"], t=a["t"], stage=S2.stage3(a["stage"]),
                           request=pd.to_numeric(a["attempt"]), unchanged=a["sim_next"] >= 0.99)
                      for a in A if a["scorable"] and "sim_next" in a]).sort_values("t")
    F["passed"] = F.duplicated("fail", keep="last")
    F["cls"] = F.rid.map(cls)
    out = {}
    for lab, f in (("aoj", lambda k: cls[k] == "correct"), ("oracle", oracle)):
        r, a = R.assign(ok=[f(k) for k in R.rid]), F.assign(ok=[f(k) for k in F.rid])
        out[lab] = dict(submission_level=by_stage(r, "ok", "unchanged"), answer_level=by_stage(a, "ok", "unchanged"),
                        passed_over=by_stage(a.assign(wrong=~a.ok), "wrong", "passed"))
    F["wrong"] = F.cls != "correct"
    p, share = F[F.passed], F.groupby("stage").wrong.mean()
    out["passed_over_wrong"] = dict(observed=int(p.wrong.sum()), n=len(p), expected_from_stage=round(float(p.stage.map(share).sum()), 1),
                                    by_stage=p.stage.value_counts().to_dict())
    w = F[F.wrong].assign(fails_sample=lambda x: x.cls == "wrong_detectable")
    out["wrong_answers_passed_over_by_sample_result"] = by_stage(w, "fails_sample", "passed")
    s1 = F[(F.stage == "1") & F.wrong]
    before = s1.request.isin([5, 10, 15, 20])
    out["stage1_wrong_passed_over"] = dict(next_request_opens_a_stage=[int(s1[before].passed.sum()), int(before.sum())],
                                           other=[int(s1[~before].passed.sum()), int((~before).sum())])
    return out


def warning(D, A, sub, src, oracle):
    out = {}
    keep = ~D.problem.astype(int).isin([10, 11])
    O = D.assign(correct=[oracle(r) if s else c for r, s, c in zip(D.rid, D.scorable, D.correct)])
    for lab, X in (("aoj_all", D), ("aoj_without_10_11", D[keep]), ("oracle_all", O), ("oracle_without_10_11", O[keep])):
        r = S2.rq4(X, A, sub, src)
        out[lab] = dict(answers=r["population"], wrong=r["G4"]["wrong_sample_passing"], participants=r["G4"]["participants"], problems=r["G4"]["problems"],
                        test=dict({k: r["C4"][k] for k in ("difference", "lo", "hi")}, met=r["C4"]["confirmed"]), **{k: {m: r[k][m] for m in ("hgb_fa20", "stage_fa20")} for k in ("leave_one_participant_out", "leave_one_problem_out")})
    return out


def correctness_models(D):
    import bambi as bmb
    S = D[D.scorable].copy()
    M = pd.DataFrame(dict(y=S.correct.astype(int), severity=S.severity.fillna(S.severity.median()).astype(float),
                          stage_2=(S.stage == "2").astype(int), stage_3plus=(S.stage == "3+").astype(int),
                          provider_anthropic=(S.provider == "anthropic").astype(int), provider_google=(S.provider == "google").astype(int),
                          user=S.user, problem=S.problem, fail=S.fail)).reset_index(drop=True)
    f = "y ~ stage_2 + stage_3plus + provider_anthropic + provider_google + severity + (1|user) + (1|problem)"
    pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=2.5), **{t: bmb.Prior("Normal", mu=0, sigma=1.5) for t in S2.FIX}}
    q = lambda v, k=1: [round(k * float(np.quantile(v, z)), 2 if k == 1 else 1) for z in (.5, .025, .975)]
    out = {}
    for lab, g in (("with_failure_intercept", f + " + (1|fail)"), ("without_failure_intercept", f)):
        m = bmb.Model(g, M, family="bernoulli", priors=pri)
        i = m.fit(draws=2000, tune=2000, chains=4, target_accept=.95, random_seed=S2.SEED, progressbar=False)
        P = {s: m.predict(i, data=M.assign(stage_2=a, stage_3plus=b), kind="response_params", inplace=False).posterior["p"].mean("__obs__").values.ravel()
             for s, (a, b) in {"1": (0, 0), "2": (1, 0), "3+": (0, 1)}.items()}
        out[lab] = dict(divergences=int(i.sample_stats["diverging"].sum()), odds_ratios={v: q(np.exp(i.posterior[v].values)) for v in S2.FIX},
                        predicted_correct_percent={s: q(v, 100) for s, v in P.items()},
                        difference_from_stage_1_points={s: q(P[s] - P["1"], 100) for s in ("2", "3+")})
    return out


if __name__ == "__main__":
    O = {r["key"]: r for r in csv.DictReader(open(f"{S2.PRIV}/answers_scores.csv"))}
    oracle = lambda k: int(O[k]["compiles"]) == 1 and all(int(O[k][f"{x}_passed"]) == int(O[k][f"{x}_n"]) for x in ("sample", "random", "edge", "large"))
    D, A, sub, src = tables()
    o = dict(selection=selection(oracle), warning=warning(D, A, sub, src, oracle), correctness_by_stage=correctness_models(D))
    json.dump(o, open(os.path.join(HERE, "../results/stage_adjusted.json"), "w"), indent=1)
