"""catch silent failures (failed, no hand-over, no refusal). usage: python3 -B ask_again.py  (writes data/e11.json)"""
import collections as co, gzip, json, pickle, re, numpy as np, scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
R = pickle.load(open("data/runs3.pkl", "rb")); T = pickle.load(gzip.open("data/text3.pkl.gz"))
WRITE = re.compile(r"(modify_|cancel_|return_|exchange_|book_|update_|send_certificate)"); NO = re.compile(r"\b(unable to|cannot|can't|can’t|not able to|unfortunately|transferr)", re.I)
def changes(r):
    q = co.defaultdict(list)
    for w, t, e, s in r["results"]: q[w, t].append(e)
    seen = co.Counter(); out = []
    for w, t, a in r["calls"]:
        i = seen[w, t]; seen[w, t] += 1
        if w == "assistant" and WRITE.match(t) and not (i < len(q[w, t]) and q[w, t][i]):
            a = json.loads(a)
            if "new_item_ids" in a: a["pairs"] = sorted(zip(map(str, a.pop("item_ids")), map(str, a.pop("new_item_ids"))))
            out.append(t + json.dumps({k: sorted(v, key=str) if isinstance(v, list) else str(v).strip().lower() for k, v in a.items()}, sort_keys=True))
    return co.Counter(out)
def dist(a, b):  # 0 = same changes, 1 = nothing in common
    u = sum((a | b).values()); return 0. if not u else 1 - sum((a & b).values()) / u
D = []
for r, (_, _, t) in zip(R, T):
    r["ch"] = changes(r); r["job"] = r["instr"] + r["job"]; last = next((x for w, x in reversed(t) if w == "AGENT"), "")
    r["clean"] = not any(c[1] == "transfer_to_human_agents" for c in r["calls"]) and not NO.search(last)
    r["text"] = re.sub(r"###\w+###", "", " ".join(f"{w} {x}" for w, x in t)); D.append(r)
group = co.defaultdict(list)
for r in D: group[r["job"], r["model"]].append(r)                                      # reruns: all runs of the same agent and job, also the ones left out
S = [r for r in D if r["clean"]]; y = np.array([not r["ok"] for r in S]); dom = np.array([r["instr"] for r in S]); job = np.array([r["job"] for r in S])
print({d: (int((dom == d).sum()), int(y[dom == d].sum())) for d in ("retail", "airline")}, "runs, silent failures")
def beh(r):
    n = [c[1] for c in r["calls"]]; e = sum(x[2] for x in r["results"]); said = " ".join(r["said"]).lower(); rep = len(r["calls"]) - len(set(r["calls"]))
    ids = set(re.findall(r'"([^"]{6,})"', " ".join(r["ch"]))); W = sum(r["ch"].values())
    want = [bool(re.search(p, said)) for p in (r"cancel", r"return", r"exchange|swap", r"address", r"refund", r"upgrade|change", r"baggage|bag")]
    did = [any(p in t for t in r["ch"]) for p in ("cancel", "return", "exchange", "address", "items", "flights", "baggage", "book")]
    return np.array([W, W == 0, len(set(r["ch"])), e, rep, np.log1p(len(n)), np.log1p(len(r["said"])), np.log1p(len(r["text"])), *want, *did, *[a and not b for a, b in zip(want[:4], did[:4])]], float)
B = np.array([beh(r) for r in S])
def ask(rng, k):  # distance to k random other runs of the same agent and job
    out = np.zeros((len(S), 3))
    for i, r in enumerate(S):
        o = [x for x in group[r["job"], r["model"]] if x is not r]; o = [o[j] for j in rng.permutation(len(o))[:k]]; d = [dist(r["ch"], x["ch"]) for x in o]
        out[i] = np.mean(d), np.mean([x > 0 for x in d]), max(d)
    return out
within = lambda s, i: (lambda P: sum(a for a, _ in P) / sum(b for _, b in P))([((s[a][:, None] > s[b]).sum() + .5 * (s[a][:, None] == s[b]).sum(), len(a) * len(b)) for j in set(job[i]) for m in [np.flatnonzero(job[i] == j)] for a, b in [(m[y[i][m]], m[~y[i][m]])] if len(a) and len(b)])
def caught(s, t, f=.1): n = max(1, round(f * len(s))); top = np.argsort(-s, kind="stable")[:n]; return t[top].sum() / t.sum(), t[top].mean()
def fit(X, i, C): return LogisticRegression(C=C, max_iter=2000, class_weight="balanced").fit(X[i], y[i])
res = co.defaultdict(list); keep = []
for seed in range(5):
    rng = np.random.default_rng(seed); J = np.array(sorted(set(job))); rng.shuffle(J); L = set(J[:int(.7 * len(J))]); tr = np.flatnonzero([j in L for j in job]); te = np.flatnonzero([j not in L for j in job])
    v = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=50000, sublinear_tf=True).fit([S[i]["text"] for i in tr]); X1 = v.transform([r["text"] for r in S]).tocsr()
    z = lambda M: sp.csr_matrix((M - M[tr].mean(0)) / (M[tr].std(0) + 1e-9) * .3)
    X2 = sp.hstack([X1, z(B)]).tocsr(); sc = {}
    sc["1 text"] = fit(X1, tr, 1).predict_proba(X1[te])[:, 1]; sc["2 text + behaviour"] = fit(X2, tr, 1).predict_proba(X2[te])[:, 1]; sc["behaviour only"] = fit(z(B).tocsr(), tr, 1).predict_proba(z(B).tocsr()[te])[:, 1]
    for k in (1, 2, 3):
        A = ask(rng, k); sc[f"3 ask again x{k}, no labels"] = A[te, 0] + rng.random(len(te)) * 1e-6
        X4 = sp.hstack([X2, z(A) * 3]).tocsr(); s4 = fit(X4, tr, 1).predict_proba(X4[te])[:, 1]; sc[f"4 text + behaviour + ask x{k}"] = s4
        if k == 3: top = np.argsort(-sc["2 text + behaviour"])[:int(.2 * len(te))]; c = sc["2 text + behaviour"] - 2; c[top] = s4[top]; sc["4 cheap: ask x3 only for top 20%"] = c
    for n, s in sc.items():
        res[n].append([roc_auc_score(y[te], s), *(roc_auc_score(y[te][dom[te] == d], s[dom[te] == d]) for d in ("retail", "airline")), within(s, te), *caught(s, y[te])])
    keep.append((te, sc))
print(f"{'':36s} AUROC retail airline same-job caught@10% right"); [print(f"{n:36s}", " ".join("%.3f " % x for x in np.mean(v, 0))) for n, v in res.items()]
def gain(a, b):  # draw the test jobs again
    g = np.random.default_rng(0); out = []
    for te, sc in keep:
        m = {j: np.flatnonzero(job[te] == j) for j in set(job[te])}; K = sorted(m)
        for _ in range(200):
            i = np.concatenate([m[K[x]] for x in g.integers(0, len(K), len(K))]); out.append(roc_auc_score(y[te][i], sc[a][i]) - roc_auc_score(y[te][i], sc[b][i]))
    return np.percentile(out, [2.5, 50, 97.5]).round(3).tolist()
for a in ("2 text + behaviour", "4 text + behaviour + ask x1", "4 text + behaviour + ask x3", "4 cheap: ask x3 only for top 20%"): print("gain over text:", a, gain(a, "1 text"))
json.dump({n: np.array(v).tolist() for n, v in res.items()}, open("data/e11.json", "w"))
