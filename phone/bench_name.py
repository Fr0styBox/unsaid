"""Benchmark B: name the step that the agent missed (phone). Free labels: steps that passing runs of the same job took and this failed run did not. Only other jobs are used to learn.
usage: python3 -B bench_name.py data/parts2.npz"""
import collections as co, glob, gzip, json, pickle, re, sys, numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
R = pickle.load(open("data/runs2.pkl", "rb")); T = pickle.load(gzip.open("data/text2.pkl.gz")); V = np.load(sys.argv[1])["V"].astype(np.float32); K = {k: v for k, v in json.load(open("judges/key.json")).items() if k.startswith("telecom")}
LOOK = re.compile(r"^(check_|get_|can_|run_speed|think|calculate)"); did = [{c[1] for c in r["calls"] if not LOOK.match(c[1])} for r in R]
at = {(r["job"], r["trial"]): i for i, r in enumerate(R) if r["model"] == "o4-mini" and r["instr"] == "manual" and r["way"] == "default"}; q = [(k, at[v["job"], v["trial"]]) for k, v in K.items() if v["missed"]]; assert all(not R[i]["ok"] for _, i in q); held = {v["job"] for v in K.values()}
te43 = [i for _, i in q]; truth43 = [{m[0] for m in K[k]["missed"]} for k, _ in q]
AREA = [("roaming", "roaming"), ("data limit", "refuel|data_usage"), ("vpn", "vpn"), ("apn", "apn"), ("network mode", "network_mode"), ("app permission", "app_"), ("wifi calling", "wifi_calling"), ("sim", "sim"), ("data saver", "data_saver|data_restriction"), ("airplane", "airplane"), ("bill", "payment|bill"), ("hand over", "transfer")]
area = lambda t: next((a for a, p in AREA if t and re.search(p, t)), t)                                       # "check_vpn_status" and "disconnect_vpn" are the same problem
def learn(held, te):
    good = co.defaultdict(list)
    for i, r in enumerate(R):
        if r["ok"] and r["job"] not in held: good[r["job"]].append(did[i])
    need = {j: {t for t, c in co.Counter(t for d in g for t in d).items() if c >= .8 * len(g)} for j, g in good.items() if len(g) >= 3}   # steps that at least 80% of the passing runs took
    tr = np.array([i for i, r in enumerate(R) if not r["ok"] and not r["fresh"] and r["job"] in need and need[r["job"]] - did[i]]); LAB = [need[R[i]["job"]] - did[i] for i in tr]
    steps = [t for t, c in co.Counter(t for l in LAB for t in l).most_common() if c >= 20]; Y = np.array([[t in l for t in steps] for l in LAB]); n = co.Counter(R[i]["job"] for i in tr); w = 1 / np.array([n[R[i]["job"]] for i in tr])   # each job counts the same
    def fit(A, B, C): return np.stack([LogisticRegression(C=C, max_iter=1000, class_weight="balanced").fit(A, Y[:, j], sample_weight=w / w.mean()).predict_proba(B)[:, 1] for j in range(len(steps))], 1)
    v = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=50000, sublinear_tf=True).fit([TX[i] for i in tr]); names = sorted({c[1] for i in tr for c in R[i]["calls"]}); cnt = lambda I: np.array([[np.log1p(sum(c[1] == t for c in R[i]["calls"])) for t in names] for i in I])
    F = V.reshape(len(V), -1); m, s = F[tr].mean(0), np.where(F[tr].std(0) > 1e-6, F[tr].std(0), 1); C1, C2 = cnt(tr), cnt(te); cm, cs = C1.mean(0), np.where(C1.std(0) > 0, C1.std(0), 1)
    P = {"always the most common steps": np.tile((Y * w[:, None]).sum(0), (len(te), 1)), "counts + head": fit((C1 - cm) / cs * .3, (C2 - cm) / cs * .3, 1), "text model + head": fit(v.transform([TX[i] for i in tr]), v.transform([TX[i] for i in te]), 1), "reader + head": fit((F[tr] - m) / s, (F[te] - m) / s, .001)}
    P["reader + text"] = (P["reader + head"] + P["text model + head"]) / 2
    print(len(tr), "failed runs from", len(n), "jobs to learn from;", len(te), "test runs;", len(steps), "steps")
    return {n: [[steps[j] for j in np.argsort(-p, kind="stable") if steps[j] not in did[i]][:2] for p, i in zip(M, te)] for n, M in P.items()}
def show(n, G, truth):
    hit = lambda f, k: 100 * np.mean([bool({f(x) for x in g[:k] if x} & {f(x) for x in t}) for g, t in zip(G, truth)])
    print(f"{n:38s}" + "   ".join("%3.0f%%" % hit(f, k) for f in (str, area) for k in (1, 2)))
TX = [" ".join(f"{w} {x}" for w, x in t[2]) for t in T]; top = f"{'':38s}exact step: 1 name, 2 names | problem area: 1 name, 2 names"
G = learn(held, te43); print("\nThe 43 failed traces that the AI judges read\n" + top)
for n, g in G.items(): show(n, g, truth43)
for a in ("haiku", "sonnet"):
    N = {x["id"]: x for g in glob.glob(f"judges/out_{a}_telecom*.jsonl") for l in open(g) if l.strip() for x in [json.loads(l)]}
    show(a + " reads the trace and the manual", [[N[k]["missing_tool"], N[k]["wrong_tool"]] for k, _ in q], truth43)
print("\nAll failed runs with a key, 5 parts, always unseen jobs"); J = np.array(sorted({r["job"] for r in R})); np.random.default_rng(0).shuffle(J); print("jobs that differ only in the customer:", len(J) - len({re.sub(r"\[PERSONA.*", "", j) for j in J})); A = co.defaultdict(list); W = []
for f in range(5):
    h = set(J[f::5]); te = [i for i, r in enumerate(R) if r["job"] in h and not r["ok"] and r["failed_actions"] and not r["fresh"]]; W += [{x.split(":")[1] for x in R[i]["failed_actions"]} for i in te]
    for n, g in learn(h, te).items(): A[n] += g
print(len(W), "runs\n" + top); [show(n, g, W) for n, g in A.items()]
