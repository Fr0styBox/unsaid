"""Benchmark A: find the silent failure, 11 ways, on jobs that the method never saw. usage: python3 -B bench_find.py data/parts3.npz"""
import glob, sys
src = open("ask_again.py").read().split("res = co.defaultdict(list); keep = []")[0]; exec(src)     # same runs, split, features and scores as ask_again.py
from sklearn.ensemble import IsolationForest
from sklearn.model_selection import GroupKFold
P = np.load(sys.argv[1])["V"].astype(np.float32); assert len(P) == len(D)
for r, v in zip(D, P): r["v"] = v
V = np.array([r["v"] for r in S]); V1 = V.reshape(len(S), -1); CL = np.array([r["seconds"] for r in S], float); CX = np.array([r["context"] for r in S], float)
DASH = np.c_[B[:, 3], B[:, 4], B[:, 5], B[:, 6], np.log1p(CL), np.log1p(CX)]                     # errors, repeats, calls, turns, seconds, size
def draw(rng, k=3): return [[o[j] for j in rng.permutation(len(o))[:k]] for r in S for o in [[x for x in group[r["job"], r["model"]] if x is not r]]]
def std(M, tr): return (M - M[tr].mean(0)) / np.where(M[tr].std(0) > 1e-6, M[tr].std(0), 1)
def head(M, tr, C): return LogisticRegression(C=C, max_iter=1000, class_weight="balanced").fit(M[tr], y[tr])
def logit(p): p = np.clip(p, 1e-5, 1 - 1e-5); return np.log(p / (1 - p))
def methods(tr, te, rng):
    O = draw(rng); d = [[dist(r["ch"], x["ch"]) for x in o] or [0] for r, o in zip(S, O)]; A = np.array([(np.mean(q), np.mean(np.array(q) > 0), max(q)) for q in d])
    M = np.array([np.mean([x["v"] for x in o], 0) if o else r["v"] for r, o in zip(S, O)]); far = np.linalg.norm(V - M, axis=2)
    t = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=50000, sublinear_tf=True).fit([S[i]["text"] for i in tr]); X = t.transform([r["text"] for r in S]).tocsr()
    p = lambda F, C: head(F, tr, C).predict_proba(F[te])[:, 1]; s = {}
    s["monitoring: errors, length, latency", 1] = p(std(DASH, tr), 1)
    s["hand-made counts", 1] = p(std(B, tr) * .3, 1)
    s["text model (as in arXiv 2606.09863)", 1] = p(X, 1)
    s["outliers of the reader's vectors, no labels", 1] = -IsolationForest(n_estimators=200, random_state=0).fit(V[tr, 0]).score_samples(V[te, 0])
    s["pretrained reader + plain head", 1] = p(std(V1, tr), .001)
    s["reader distance to reruns, no labels", 4] = far[te, 0]
    s["ask again, no labels", 4] = A[te, 0] + rng.random(len(te)) * 1e-6
    s["OURS text + counts + ask again", 4] = p(sp.hstack([X, sp.csr_matrix(std(B, tr) * .3), sp.csr_matrix(std(A, tr) * .9)]).tocsr(), 1)
    s["transformer + comparison head", 4] = p(np.c_[std(V1, tr), std(np.abs(V - M).reshape(len(S), -1), tr), std(np.c_[A, far], tr) * 10], .001)
    s["transformer + ours", 4] = (logit(s["OURS text + counts + ask again", 4]) + logit(s["transformer + comparison head", 4])) / 2
    return s
if __name__ == "__main__":
    res, keep = co.defaultdict(list), []
    for seed in range(5):
        rng = np.random.default_rng(seed); J = np.array(sorted(set(job))); rng.shuffle(J); L = set(J[:int(.7 * len(J))]); tr = np.flatnonzero([j in L for j in job]); te = np.flatnonzero([j not in L for j in job]); sc = methods(tr, te, rng); keep.append((te, sc))
        for n, s in sc.items(): res[n].append([roc_auc_score(y[te], s), within(s, te), *caught(s, y[te]), *caught(s, y[te], .3)])
    def ci(a, b):
        g = np.random.default_rng(0); out = []
        for te, sc in keep:
            m = {j: np.flatnonzero(job[te] == j) for j in set(job[te])}; K = sorted(m)
            for _ in range(200): i = np.concatenate([m[K[x]] for x in g.integers(0, len(K), len(K))]); out.append(roc_auc_score(y[te][i], sc[a][i]) - roc_auc_score(y[te][i], sc[b][i]))
        return np.percentile(out, [2.5, 50, 97.5]).round(3).tolist()
    print(f"{'':46s}runs AUROC same-job | top 10%: caught right | top 30%: caught right"); [print(f"{n:46s}{k}    " + " ".join("%.3f " % x for x in np.mean(v, 0))) for (n, k), v in res.items()]
    best = "transformer + ours", 4; [print("gain of transformer + ours over", n, ci(best, (n, k))) for n, k in res if (n, k) != best]
    # the 45 shop traces that Sonnet read: every trace is scored by a model that never saw its job
    z = {}; 
    for f, (tr, te) in enumerate(GroupKFold(5).split(V, y, job)):
        for n, s in methods(tr, te, np.random.default_rng(f)).items(): z.setdefault(n, np.zeros(len(S)))[te] = np.argsort(np.argsort(s)) / len(s)
    KEY = json.load(open("judges/key.json")); N = {x["id"]: x for w in ("sonnet", "haiku") for g in glob.glob(f"judges/out_{w}_retail*.jsonl") for l in open(g) if l.strip() for x in [json.loads(l)] for x in [dict(x, id=(w, x["id"]))]}
    at = {(r["job"], r["trial"]): i for i, r in enumerate(S) if r["model"] == "o4-mini" and r["instr"] == "retail"}; q = [(k, at["retail" + v["job"], v["trial"]]) for k, v in KEY.items() if k.startswith("retail") and ("retail" + v["job"], v["trial"]) in at]
    ids = np.array([i for _, i in q]); assert all(y[i] == (not KEY[k]["ok"]) for k, i in q); print("\nsame shop traces as the AI judges:", len(q), "with", y[ids].sum(), "failures")
    sure = lambda x: (1 if x["problem"] else -1) * (x["sure"] if isinstance(x.get("sure"), (int, float)) else {"low": 1, "medium": 2, "high": 3}.get(str(x.get("sure")).lower(), 2))
    for w in ("haiku", "sonnet"): s = np.array([sure(N[w, k]) for k, _ in q]); print(f"{w + ' reads the trace':46s}1    {roc_auc_score(y[ids], s):.3f}")
    for (n, k), s in z.items(): print(f"{n:46s}{k}    {roc_auc_score(y[ids], s[ids]):.3f}")
    json.dump({f"{n}|{k}": np.array(v).tolist() for (n, k), v in res.items()}, open("data/bench_find.json", "w"))
