"""Idea 1: does adding the other agents' runs of the same job find more silent failures? usage: python3 -B more_agents.py data/parts3.npz"""
exec(open("bench_jev.py").read().split("rk = lambda")[0])     # runs, Jev answers (LJ), bench_find.py helpers, engine.risk, exactly as there
run = lambda r: (frozenset(r["ch"]), "", len(r["calls"]), sum(x[2] for x in r["results"]))
same = co.defaultdict(list)
for r in D: same[r["job"]].append(r)
others = [[x for x in same[r["job"]] if x["model"] != r["model"]] for r in S]
res, boot = co.defaultdict(list), []
for seed in range(5):
    rng = np.random.default_rng(seed); K = np.array(sorted(set(job))); rng.shuffle(K); L = set(K[:int(.7 * len(K))]); tr = np.flatnonzero([j in L for j in job]); te = np.flatnonzero([j not in L for j in job])
    O = draw(np.random.default_rng(seed)); g = np.random.default_rng(100 + seed)
    own = np.array([risk(run(r), [run(x) for x in o]) if o else 0 for r, o in zip(S, O)])
    oth = np.array([risk(run(r), [run(x) for x in o]) if o else a for r, o, a in zip(S, others, own)])
    one = [[q[g.integers(len(q))] for m in sorted({x["model"] for x in o}) for q in [[x for x in o if x["model"] == m]]] for o in others]
    C = np.array([risk(run(r), [run(x) for x in o]) if o else 0 for r, o in zip(S, one)])
    noise = np.random.default_rng(seed).random(len(te)) * 1e-6; sc = {n: s[te] + noise for n, s in (("A", own), ("B", np.array([risk(run(r), [run(x) for x in a] or [run(r)], [run(x) for x in b]) for r, a, b in zip(S, O, others)])), ("C", C))}
    for n, X in (("A+J", own[:, None]), ("B+J", np.c_[own, oth])): M = np.c_[std(LJ, tr), std(X, tr)]; sc[n] = head(M, tr, 1).predict_proba(M[te])[:, 1]
    boot.append((te, sc))
    for n, s in sc.items():
        read = np.searchsorted(np.cumsum(y[te][np.argsort(-s, kind="stable")]), .8 * y[te].sum()) + 1
        row = [roc_auc_score(y[te], s), caught(s, y[te])[1], read, read / len(te)]
        for d in ("retail", "airline"): m = dom[te] == d; row += [roc_auc_score(y[te][m], s[m]), caught(s[m], y[te][m])[1]]
        res[n].append(row)
NAMES = ["AUROC", "right@10%", "read for 80%", "share read", "retail AUROC", "retail right@10%", "airline AUROC", "airline right@10%"]
print("test runs, failures by split:", [(len(te), int(y[te].sum())) for te, _ in boot])
for n, v in res.items():
    print(f"\n{n}")
    for name, col in zip(NAMES, np.array(v).T): print(f"  {name:18s} mean {col.mean():8.3f} | splits " + " ".join("%.3f" % x for x in col))
g = np.random.default_rng(0)
for a, b in (("B", "A"), ("B+J", "A+J")):
    out = []
    for te, sc in boot:
        m = {j: np.flatnonzero(job[te] == j) for j in set(job[te])}; Kk = sorted(m)
        for _ in range(300): i = np.concatenate([m[Kk[x]] for x in g.integers(0, len(Kk), len(Kk))]); out.append((roc_auc_score(y[te][i], sc[a][i]) - roc_auc_score(y[te][i], sc[b][i]), caught(sc[a][i], y[te][i])[1] - caught(sc[b][i], y[te][i])[1]))
    d = np.mean(res[a], 0) - np.mean(res[b], 0)
    print(f"\n{a} minus {b}: AUROC {d[0]:+.4f}, right@10% {d[1]:+.4f}; bootstrap [2.5, 50, 97.5] AUROC, right@10%:", np.percentile(out, [2.5, 50, 97.5], 0).round(3).T.tolist(), "| KEEP" if d[0] >= .02 and d[1] >= 0 else "| DROP")
# what could make the gain false
q = lambda v: (min(v), float(np.median(v)), max(v))
print("\nown reruns used (min, median, max):", q([len(o) for o in O]), "| other-agent runs in B:", q([len(o) for o in others]), "empty:", sum(not o for o in others), "| runs in C:", q([len(o) for o in one]))
key = [(r["job"], r["model"], r["trial"]) for r in D]; print("D:", len(D), "S:", len(S), "| duplicate (job, agent, trial):", len(key) - len(set(key)), "| ways:", sorted({r["way"] for r in D}), "| agents:", sorted({r["model"] for r in D}))
full = [(r["job"], str(r["calls"]), str(r["said"]), r["seconds"]) for r in D]; print("identical full runs:", len(full) - len(set(full)))
