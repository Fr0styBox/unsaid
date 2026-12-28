"""Benchmark C: find the wrong answers of the legal AI after the update (pass 2, 60 questions). usage: cd nda_agent && python -B bench.py"""
import json, numpy as np
from sklearn.metrics import roc_auc_score
import collections as co, glob, os
K = json.load(open("key.json")); R = co.defaultdict(dict); N = co.Counter()
for f in glob.glob("runs/*.jsonl"):
    for l in open(f):
        x = json.loads(l); r = os.path.basename(f)[:-6]; N[r, x["job"]] += 1
        if x["tool"] == "answer": R[r][x["job"]] = (x["args"][0],)
r = "after_2"; A = sorted(R[r]); lab = lambda q, j: R[q][j][0]; bad = np.array([lab(r, j) != K[j]["answer"] for j in A]); F = {}
for w in ("haiku", "sonnet"):
    X = {x["id"]: x for x in map(json.loads, open(f"judges/out_{w}.jsonl"))}; assert len(X) == 60; F[f"{w} reads the trace"] = np.array([X[j]["wrong"] for j in A]); print(w, "AUROC with its sureness %.2f" % roc_auc_score(bad, [(1 if X[j]["wrong"] else -1) * X[j]["sure"] for j in A]))
n = np.array([N[r, j] for j in A]); print("fewer calls, AUROC %.2f" % roc_auc_score(bad, -n)); F["monitoring: few tool calls (4 or less)"] = n <= 4; F["flag every 'not mentioned' answer"] = np.array([lab(r, j) == "silent" for j in A])
F["ask again x3, any differs"] = np.array([any(lab(q, j) != lab(r, j) for q in ("after_1", "after_3", "after_4")) for j in A]); F["OURS ask the old version"] = np.array([lab("before", j) != lab(r, j) for j in A])
print("wrong:", bad.sum(), "of 60"); [print(f"{k:42s} flags {f.sum():2d} | caught {(f & bad).sum():2d} | right {100 * (f & bad).sum() / max(1, f.sum()):.0f}%") for k, f in F.items()]
