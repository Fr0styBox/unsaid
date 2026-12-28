"""Benchmark: Jev alone, and Unsaid with Jev, on the same runs, splits and top 10% as bench_find.py, and on the 24 wrong legal answers. usage: python3 -B bench_jev.py data/parts3.npz"""
import json, sys
sys.path.insert(0, "../engine"); from engine import risk
src = open("bench_find.py").read().split('if __name__ == "__main__":')[0]; exec(src)
Z = {x["id"]: x for x in map(json.loads, open("judges/jev_shop.jsonl"))}; ix = {id(r): i for i, r in enumerate(D)}; QS = [k for k in Z[0] if k not in ("id", "tokens")]; miss = [i for i in range(len(D)) if i not in Z]; print("missing", miss)
for i in miss: Z[i] = {k: float(np.median([z[k] for z in Z.values()])) for k in QS}
J8 = np.array([[Z[ix[id(r)]][k] for k in QS] for r in S]); LJ = np.log(np.clip(J8, .01, .99) / (1 - np.clip(J8, .01, .99))); peers = lambda r: [x for x in group[r["job"], r["model"]] if x is not r]
rk = lambda s: np.argsort(np.argsort(s)) / len(s); res = co.defaultdict(list); boot = []
for seed in range(5):
    rng = np.random.default_rng(seed); K = np.array(sorted(set(job))); rng.shuffle(K); L = set(K[:int(.7 * len(K))]); tr = np.flatnonzero([j in L for j in job]); te = np.flatnonzero([j not in L for j in job])
    sc = methods(tr, te, rng); keepn = {n: sc[n] for n in sc if n[0] in ("monitoring: errors, length, latency", "text model (as in arXiv 2606.09863)", "pretrained reader + plain head", "ask again, no labels", "OURS text + counts + ask again")}
    O = draw(np.random.default_rng(seed)); A = np.array([(np.mean(q), np.mean(np.array(q) > 0), max(q)) for r, o in zip(S, O) for q in [[dist(r["ch"], x["ch"]) for x in o] or [0]]])
    run = lambda r: (frozenset(r["ch"]), "", len(r["calls"]), sum(x[2] for x in r["results"]))
    keepn["UNSAID engine.py, no labels", 4] = np.array([risk(run(S[i]), [run(x) for x in O[i]]) if O[i] else 0 for i in te]) + rng.random(len(te)) * 1e-6
    keepn["JEV main question, no labels", 1] = J8[te, 0]; keepn["JEV 8 questions, mean, no labels", 1] = np.c_[J8[te, :7], 1 - J8[te, 7]].mean(1)
    keepn["JEV 8 questions + head", 1] = head(std(LJ, tr), tr, 1).predict_proba(std(LJ, tr)[te])[:, 1]
    keepn["UNSAID + JEV main, no labels", 4] = rk(sc["ask again, no labels", 4]) + rk(J8[te, 0])
    M = np.c_[std(LJ, tr), std(A, tr)]; keepn["UNSAID + JEV + head", 4] = head(M, tr, 1).predict_proba(M[te])[:, 1]
    E = np.array([risk(run(S[i]), [run(x) for x in O[i]]) if O[i] else 0 for i in range(len(S))])[:, None]; M = np.c_[std(LJ, tr), std(E, tr)]
    keepn["UNSAID engine.py + JEV + head", 4] = head(M, tr, 1).predict_proba(M[te])[:, 1]
    boot.append((te, keepn))
    for n, s in keepn.items(): res[n].append([roc_auc_score(y[te], s), *caught(s, y[te]), *caught(s, y[te], .3)])
print("\nAUROC | top 10%: caught, right | top 30%"); [print(f"{n:42s}{k}  " + " ".join("%.3f" % x for x in np.mean(v, 0)) + "   right by split " + " ".join("%.2f" % x[2] for x in v)) for (n, k), v in res.items()]
KEY = json.load(open("../nda_agent/key.json")); N = {x["id"]: x for x in map(json.loads, open("judges/jev_nda.jsonl"))}; an = {}
for l in open("../nda_agent/runs/after_2.jsonl"):
    x = json.loads(l)
    if x["tool"] == "answer": an[x["job"]] = x["args"][0]
I = sorted(an); bad = np.array([an[j] != KEY[j]["answer"] for j in I]); p = np.array([N[j]["main"] for j in I]); print("\nlegal: wrong", bad.sum(), "AUROC %.3f" % roc_auc_score(bad, p), "flags at .5:", (p > .5).sum(), "caught", (bad & (p > .5)).sum(), "| top 15: caught", bad[np.argsort(-p)[:15]].sum())
json.dump({f"{n}|{k}": np.mean(v, 0).tolist() for (n, k), v in res.items()}, open("data/bench_jev.json", "w"))
# is the gain of Unsaid over Jev alone safe? both with labels, the test jobs are drawn again
g = np.random.default_rng(0)
for a, b in ((("UNSAID engine.py + JEV + head", 4), ("JEV 8 questions + head", 1)), (("UNSAID + JEV + head", 4), ("ask again, no labels", 4)), (("ask again, no labels", 4), ("JEV main question, no labels", 1))):
    out = []
    for te, sc in boot:
        m = {j: np.flatnonzero(job[te] == j) for j in set(job[te])}; Kk = sorted(m)
        for _ in range(300): i = np.concatenate([m[Kk[x]] for x in g.integers(0, len(Kk), len(Kk))]); out.append((roc_auc_score(y[te][i], sc[a][i]) - roc_auc_score(y[te][i], sc[b][i]), caught(sc[a][i], y[te][i])[1] - caught(sc[b][i], y[te][i])[1]))
    print(a[0], "minus", b[0], "AUROC, right at 10%:", np.percentile(out, [2.5, 50, 97.5], 0).round(3).T.tolist())
