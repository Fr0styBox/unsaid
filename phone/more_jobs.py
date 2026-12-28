"""is small data the reason? Learning curve by number of different jobs, and by runs for each job."""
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

res = co.defaultdict(list)
for seed in range(8):
    rng = np.random.default_rng(seed); J = np.array(sorted(set(job))); rng.shuffle(J); cut = int(.7 * len(J)); LJ, TJ = J[:cut], set(J[cut:]); te = np.flatnonzero([j in TJ for j in job]); A = ask(rng, 3); by = {j: rng.permutation(np.flatnonzero(job == j)) for j in LJ}
    def go(name, tr):
        if len(set(y[tr])) < 2: return
        v = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=50000, sublinear_tf=True).fit([S[i]["text"] for i in tr]); X = v.transform([S[i]["text"] for i in np.r_[tr, te]]).tocsr(); n = len(tr); yy = y[tr]
        for f, F in (("text+behaviour", B), ("+ask x3", np.c_[B, A])):
            Z = sp.hstack([X, sp.csr_matrix((F[np.r_[tr, te]] - F[tr].mean(0)) / np.where(F[tr].std(0) > 0, F[tr].std(0), 1) * (.3 if f[0] == "t" else .5))]).tocsr()
            res[f, name].append((roc_auc_score(y[te], LogisticRegression(max_iter=2000, class_weight="balanced").fit(Z[:n], yy).predict_proba(Z[n:])[:, 1]), n))
    for n in (7, 14, 28, 56, len(LJ)): go(f"{n:3d} jobs, all runs", np.concatenate([by[j] for j in LJ[:n]]))
    for n, k in ((14, 14), (28, 7), (98, 2)): go(f"about 196 runs from {n} jobs", np.concatenate([by[j][:k] for j in LJ[:n]]))
for (f, n), v in res.items(): print(f"{f:16s}{n:34s} runs {np.mean([x[1] for x in v]):6.0f}  AUROC {np.mean([x[0] for x in v]):.3f}  spread over splits {np.std([x[0] for x in v]):.3f}")
