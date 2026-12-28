"""Numbers of the legal scene -> docs/legal.js. usage: cd nda_agent && python -B page_data.py"""
import collections as co, glob, json, os
K = json.load(open("key.json")); J = json.load(open("jobs.json")); R = co.defaultdict(dict); N = co.Counter()
for f in sorted(glob.glob("runs/*.jsonl")):
    for l in open(f):
        x = json.loads(l); x["run"] = os.path.basename(f)[:-6]; N[x["run"], x["job"]] += 1
        if x["tool"] == "answer": R[x["run"]][x["job"]] = (x["args"][0], int(x["args"][1]) if x["args"][1].lstrip("-").isdigit() else None, " ".join(x["args"][2:]))
A = sorted(R["after_1"]); NN = ["after_1", "after_2", "after_3", "after_4"]; SHOW = "after_2"
wrong = lambda r: sum(R[r][j][0] != K[j]["answer"] for j in A); calls = lambda r: sum(N[r, j] for j in A) / len(A); silent = lambda r: sum(R[r][j][0] == "silent" for j in A); avg = lambda f: sum(map(f, NN)) / 4
def side(r, j): a, c, n = R[r][j]; return dict(answer=a, clause=c, note=n)
def clause(j, c): t = J[j]["clauses"][c]; return t[:620] + ("..." if len(t) > 620 else "")
jobs = []
for j in A:
    o, n = side("before", j), side(SHOW, j); x = dict(id=j, changed=o["answer"] != n["answer"])
    if x["changed"]:
        c = next((s["clause"] for s in (o, n) if s["clause"] not in (None, -1)), (K[j]["clauses"] or [None])[0])
        x.update(topic=J[j]["topic"], ask=J[j]["statement"], old=o, new=n, key=K[j]["answer"], shown=c, text=clause(j, c) if c is not None else "")
    jobs.append(x)
ch = [x for x in jobs if x["changed"]]; lost = [x for x in ch if x["new"]["answer"] == "silent"]
suspects = {r: [j for j in A if R[r][j][0] != R["before"][j][0]] for r in NN}; right = {r: sum(R[r][j][0] != K[j]["answer"] for j in s) for r, s in suspects.items()}
rnd = lambda v: round(v, 1)
bars = {k: dict(wrong=w, calls=rnd(c)) for k, w, c in (("before", wrong("before"), calls("before")), ("after", wrong(SHOW), calls(SHOW)), ("no_search", wrong("undo_search"), calls("undo_search")), ("no_instructions", wrong("undo_instructions"), calls("undo_instructions")))}
assert bars["after"]["wrong"] == 24 and bars["before"]["wrong"] == 14
out = dict(jobs=jobs, n=len(A), changed=len(ch), lost=len(lost), new_wrong=sum(x["new"]["answer"] != x["key"] for x in ch), wrong_total=wrong(SHOW),
           signs=dict(calls=[rnd(calls("before")), rnd(calls(SHOW))], silent=[silent("before"), silent(SHOW)]), bars=bars, passes=[wrong(r) for r in NN],
           ask_old=dict(flags=rnd(sum(map(len, suspects.values())) / 4), caught=sum(right.values()) / 4, right=round(100 * sum(right.values()) / sum(map(len, suspects.values())))),
           same_wrong=sum(len({R[r][j][0] for r in NN}) == 1 and R["after_1"][j][0] != K[j]["answer"] for j in A),
           rules=dict(old=open("instructions_old.md").read().split("\n")[2][2:], new=open("instructions_new.md").read().split("\n")[2][2:]))
open("../docs/legal.js", "w").write("window.LEGAL = " + json.dumps(out, indent=1) + ";\n"); print({k: v for k, v in out.items() if k != "jobs"})
