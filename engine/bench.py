"""How good is the engine on day 1, and after n confirmed runs? Jobs that it never saw, 20 random splits.
First build the data, see ../phone/README.md and ../versions/README.md. usage: cd phone && python ../engine/bench.py [APPWORLD_RUNS.pkl.gz SETUP.pkl] [shuffle]"""
import collections as co, contextlib, io, os, sys, numpy as np
from sklearn.metrics import roc_auc_score
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../versions"]
import engine, versions
def load(paths):  # -> product, job family, job, run, passed
    D = []; V, jobs, sets = versions.phone("data/runs2.pkl"); cut = lambda r, s, e: (r[0] if r else None, r[1] if r else "", s, e)
    for res, X in sets:
        for rs, xs in zip(res, X): D += [("phone support", j, j, cut(r, len(x["calls"]), sum(e[2] for e in x["results"])), x["ok"]) for j, r, x in zip(jobs, rs, xs)]
    ns = {}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("ask_again.py", encoding="utf-8").read().split("S = [r for r in D if")[0], ns)
    D += [("web shop", r["job"], r["job"], cut((frozenset(r["ch"].items()), "") if r["clean"] else None, len(r["calls"]), sum(e[2] for e in r["results"])), r["ok"]) for r in ns["D"] if r["instr"] == "retail"]
    if len(paths) == 2:
        V, fam, sets = versions.appworld(*paths)
        for res, X in sets:
            for rs, xs in zip(res, X): D += [("coding agents", f, x["task"], cut(r, x["turns"], x["errors"]), x["ok"]) for f, r, x in zip(fam, rs, xs)]
    return D
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "shuffle"]; D = load(a); g = np.random.default_rng(0); by = co.defaultdict(list); [by[d[0], d[2]].append(d) for d in D]
    for q in dict.fromkeys(d[0] for d in D):
        X, day1, y, fam = [], [], [], []
        for d in D:
            if d[0] != q or d[3][0] is None: continue                                      # empty or gave up: QA sees that at once
            o = [x[3] for x in by[q, d[2]] if x is not d]; o = [o[i] for i in g.choice(len(o), 6, replace=False)]; x = engine.signals(d[3], o); X.append(x); day1.append(1 - (x[0] + x[1]) / 2); y.append(not d[4]); fam.append(d[1])
        X, day1, y, fam = np.array(X, float), np.array(day1), np.array(y), np.array(fam); y = g.permutation(y) if "shuffle" in sys.argv else y; R = co.defaultdict(list); U0 = sorted(set(fam))
        def add(k, s, t): s = s + g.random(len(s)) * 1e-6; R[k].append((roc_auc_score(t, s), t[np.argsort(-s)[:len(s) // 10]].mean()))
        for _ in range(20):
            U = g.permutation(U0); te = np.isin(fam, U[:len(U) // 3]); tr = g.permutation(np.flatnonzero(~te)); add("day 1, no labels", day1[te], y[te])
            for n in (50, 100, 200, 500, len(tr)):
                if y[tr[:n]].sum() >= 3: add("all" if n == len(tr) else f"{n} confirmed runs", engine.learn(X[tr[:n]], y[tr[:n]])(X[te]), y[te])
        print(f"\n{q}: {len(y)} finished runs, {100 * y.mean():.0f}% are silent failures"); [print(f"   {k:20s} AUROC {np.mean(v, 0)[0]:.2f}   right in the top 10%: {100 * np.mean(v, 0)[1]:.0f}%") for k, v in R.items()]
