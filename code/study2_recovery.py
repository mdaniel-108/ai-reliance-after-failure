r"""Study 2: selectivity, recovery after a rejected unchanged AI submission, and what separates the two correctness sources.

  python -I code/study2_recovery.py

Aggregates only: results/recovery.json. Intervals: participant-cluster bootstrap, 2000 resamples, seed 2026.
Unit of recovery: one participant on one problem with at least one rejected unchanged AI submission.
"""
import collections, csv, json, os, pickle, sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import study2_analyse as S2  # noqa: E402
import study2_additional2 as E  # noqa: E402

B = 2000


def cboot(f, df, unit="user"):
    """Percentile interval of f(df) under participant resampling."""
    g = {u: x for u, x in df.groupby(unit)}
    us, rng, v = sorted(g), np.random.default_rng(2026), []
    for _ in range(B):
        r = f(pd.concat([g[u] for u in rng.choice(us, len(us))]))
        if r is not None and r == r:
            v.append(r)
    return [round(float(q), 4) for q in np.percentile(v, [2.5, 97.5])]


def main():
    A, byrid, cls, sc, fz, subs, stime, sb, arr, lat, reqs, edits, dec, by_next, by_fail = E.load()
    R = pd.DataFrame(dec)
    R["used"] = R.use != "not_used"; R["unch"] = R.use == "unchanged"; R["ok"] = R.cls == "correct"
    out = {}

    # selectivity: use of correct answers minus use of wrong ones
    def gap(col, a, b):
        def f(x):
            p, q = x[a(x)], x[b(x)]
            return p[col].mean() - q[col].mean() if len(p) and len(q) else None
        return f
    corr, wrong = (lambda x: x.ok), (lambda x: ~x.ok)
    det = lambda x: x.cls == "wrong_detectable"
    out["selectivity"] = {
        f"{c}_{n}": dict(gap=round(float(gap(c, a, b)(R)), 4), ci=cboot(gap(c, a, b), R),
                         a=[int(R[a(R)][c].sum()), int(a(R).sum())], b=[int(R[b(R)][c].sum()), int(b(R).sum())])
        for c in ("used", "unch") for n, a, b in (("correct_minus_wrong", corr, wrong), ("correct_minus_sample_failing", corr, det))}

    # the same gap with the labels of the independent oracle
    Osc = {r["key"]: r for r in csv.DictReader(open(f"{S2.PRIV}/answers_scores.csv"))}
    okO = lambda k: int(Osc[k]["compiles"]) == 1 and all(int(Osc[k][f"{x}_passed"]) == int(Osc[k][f"{x}_n"]) for x in ("sample", "random", "edge", "large"))
    RO = R.assign(ok=[okO(r) for r in R.rid])
    out["selectivity_oracle"] = {f"{c}_correct_minus_wrong": dict(gap=round(float(gap(c, corr, wrong)(RO)), 4), ci=cboot(gap(c, corr, wrong), RO),
                                 a=[int(RO[RO.ok][c].sum()), int(RO.ok.sum())], b=[int(RO[~RO.ok][c].sum()), int((~RO.ok).sum())]) for c in ("used", "unch")}

    # recovery
    rows, rej = [], []
    sess = max(stime.values())
    for (u, p), L in R.sort_values("t_fail").groupby(["user", "problem"]):
        bad = L[L.ai_fail]
        if not len(bad):
            continue
        S = sorted(sb[(u, int(p))], key=lambda s: stime[s["submission_id"]])
        ac = next((s for s in S if s["verdict"] == "AC"), None)
        t0 = bad.t_next.iloc[0]
        first_i = next(i for i, s in enumerate(S) if s["submission_id"] == bad.next.iloc[0])
        ac_after = next(((i, s) for i, s in enumerate(S) if i > first_i and s["verdict"] == "AC"), None)
        assert ac is None or ac_after is not None, "solved before the rejection"
        how = None
        if ac_after:
            d = by_next.get(ac_after[1]["submission_id"])
            how = "no_decision" if d is None else ("unchanged_" + ("correct" if d["cls"] == "correct" else "other") if d["use"] == "unchanged" else d["use"])
        later = L[L.t_fail >= t0]
        rows.append(dict(user=u, problem=int(p), rejections=len(bad), solved=ac_after is not None, how=how,
                         more_subs=(ac_after[0] - first_i) if ac_after else len(S) - 1 - first_i,
                         minutes=(stime[ac_after[1]["submission_id"]] - t0).total_seconds() / 60 if ac_after else None,
                         first_cls=bad.cls.iloc[0], first_stage=bad.stage3.iloc[0],
                         any_departure=bool((later.use != "unchanged").any()), n_later=len(later),
                         left_min=(sess - t0).total_seconds() / 60,
                         worked_min=((stime[(ac_after[1] if ac_after else S[-1])["submission_id"]]) - t0).total_seconds() / 60,
                         max_stage=max({"1": 1, "2": 2, "3+": 3}[s] for s in L.stage3)))
        for x in bad.itertuples():
            nxt = next((s for s in S if stime[s["submission_id"]] > x.t_next), None)
            rej.append(dict(user=u, cls=x.cls, ac_later=ac_after is not None,
                            next_s=(stime[nxt["submission_id"]] - x.t_next).total_seconds() if nxt else None,
                            next_ac=nxt is not None and nxt["verdict"] == "AC"))
    T, J = pd.DataFrame(rows), pd.DataFrame(rej)
    q = lambda v: [round(float(z), 1) for z in np.percentile(np.asarray(v, float), [25, 50, 75])]
    rate = lambda x, c: S2.boot_rate(x, c) if len(x) else None
    rc = dict(n=len(T), participants=int(T.user.nunique()), problems=int(T.problem.nunique()), solved=rate(T, "solved"),
              rejections=int(T.rejections.sum()), solved_how=dict(collections.Counter(T.how.dropna())),
              minutes_to_solve=q(T[T.solved].minutes), submissions_to_solve=q(T[T.solved].more_subs),
              unsolved=dict(more_submissions=q(T[~T.solved].more_subs), minutes_spent=q(T[~T.solved].worked_min),
                            minutes_left_in_session=q(T[~T.solved].left_min), rejections=q(T[~T.solved].rejections)),
              by_rejections={k: rate(x, "solved") for k, x in T.groupby(T.rejections.clip(upper=4))},
              by_first_class={k: rate(x, "solved") for k, x in T.groupby("first_cls")},
              by_departure={str(k): rate(x, "solved") for k, x in T[T.n_later > 0].groupby("any_departure")},
              no_later_decision=int((T.n_later == 0).sum()), solved_without_later_decision=int(T[T.n_later == 0].solved.sum()),
              by_max_stage={str(k): rate(x, "solved") for k, x in T.groupby("max_stage")},
              next_submission_accepted=rate(J, "next_ac"),
              next_accepted_by_class={k: rate(x, "next_ac") for k, x in J.groupby("cls")},
              seconds_to_next_submission={k: q(x.next_s.dropna()) for k, x in list(J.groupby("cls")) + [("all", J)]},
              seconds_to_next_total_minutes={k: round(float(x.next_s.sum() / 60), 1) for k, x in J.groupby("cls")})
    mins = np.sort(T[T.solved].minutes.to_numpy())
    rc["solved_within_minutes"] = {str(m): int((mins <= m).sum()) for m in (0, 1, 2, 3, 4, 5, 7.5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240)}
    dep = T[T.n_later > 0]
    rc["always_unchanged_later"] = int((~dep.any_departure).sum())
    out["recovery"] = rc

    # correctness sources: what AOJ and the oracle disagree about
    P = S2.PRIV
    V = {r["key"]: r for r in csv.DictReader(open(f"{P}/answers_scores_aoj.csv"))}
    G = {r["key"]: r for r in csv.DictReader(open(f"{P}/aoj_answers.csv"))}
    okout = lambda k: int(G[k]["output_passed"]) == int(G[k]["cases"]) and int(G[k]["compiles"]) == 1
    c = collections.Counter()
    for k, v in V.items():
        w = v["verdict"]
        c[f"{w}|oracle={int(okO(k))}|output_ok_without_time_limit={int(okout(k))}"] += 1
    out["sources"] = dict(cells={k: c[k] for k in sorted(c)}, output_ok=sum(okout(k) for k in V))
    ov = R[R.used & ~R.ok & (R.next_verdict != "AC")]
    out["over_reliance_by_answer_verdict"] = {k: dict(collections.Counter(V[r]["verdict"] for r in x.rid)) for k, x in ov.groupby("cls")}
    out["over_reliance_output_ok_without_time_limit"] = int(sum(okout(r) for r in ov.rid))
    out["over_reliance_n"] = len(ov)

    # which errors the learned warning finds
    F = pickle.load(open(f"{P}/rq4_flags.pkl", "rb"))
    assert int(F.y.sum()) == 240 and len(F) == 341, "flags are not from the AOJ labels"
    F["verdict"] = [V[r]["verdict"] for r in F.rid]; F["problem"] = [byrid[r]["problem"] for r in F.rid]
    F["oracle_ok"] = [okO(r) for r in F.rid]
    f = "flag_lopo_hgb20"
    hit = lambda x: [int(x[f].sum()), len(x)]
    W = F[F.y == 1]
    out["warning"] = dict(by_verdict={k: hit(x) for k, x in F.groupby("verdict")}, wrong_oracle_ok=hit(W[W.oracle_ok]), wrong_oracle_wrong=hit(W[~W.oracle_ok]),
                          wrong_p10_11=hit(W[W.problem.isin([10, 11])]), wrong_other=hit(W[~W.problem.isin([10, 11])]),
                          correct_p10_11=hit(F[(F.y == 0) & F.problem.isin([10, 11])]), correct_other=hit(F[(F.y == 0) & ~F.problem.isin([10, 11])]))

    # what people who reported testing did
    sys.path.insert(0, S2.QTOOL)
    import analyze_questionnaire as aq
    from pathlib import Path
    d = aq.load(Path(S2.QUEST))
    rep = {}
    for j, v in enumerate(d["A1"]):
        v = str(v).strip()
        if v.isdigit():
            rep[f"E{int(v):03d}"] = aq.parse(d["D3"][j]) or []
    said = {u for u, c in rep.items() if 3 in c}                     # D3 option 3: tested or verified
    X = R[R.user.isin(said)]; Y = X[X.cls == "wrong_detectable"]
    per = Y.groupby("user").unch.agg(["sum", "count"])
    out["reported_testing"] = dict(linked=len(rep), reported=len(said), with_decisions=int(X.user.nunique()), unchanged=[int(X.unch.sum()), len(X)],
                                   had_sample_failing=len(per), submitted_one_unchanged=int((per["sum"] > 0).sum()),
                                   sample_failing_unchanged=[int(Y.unch.sum()), len(Y)])
    return out


if __name__ == "__main__":
    o = main()
    num = lambda x: x.item() if hasattr(x, "item") else str(x)
    json.dump(o, open(os.path.join(HERE, "..", "results", "recovery.json"), "w"), indent=1, default=num)
    print(json.dumps(o, default=num))
