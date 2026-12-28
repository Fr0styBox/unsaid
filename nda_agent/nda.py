"""The tools of the NDA agent. Every call is logged: that log is the trace.
nda.py RUN JOB open | find "words" | read N | answer yes|no|silent CLAUSE "note to the lawyer"
SEARCH=short, or a RUN name that starts with "new", uses the new search tool (2 short hits). Any other name uses the old one (6 full clauses).
The log goes to runs/RUN.jsonl"""
import json, math, os, re, sys
from collections import Counter
W = os.path.dirname(os.path.abspath(__file__)); run, job, tool, *a = sys.argv[1:]; J = json.load(open(f"{W}/jobs.json"))[job]; C = J["clauses"]; new = os.environ.get("SEARCH", "short" if run.startswith("new") else "full") == "short"
words = lambda t: re.findall(r"[a-z]{3,}", t.lower())
def find(q):
    T = [Counter(words(c)) for c in C]; n = len(C); avg = sum(map(lambda t: sum(t.values()), T)) / n; s = []
    for i, t in enumerate(T):
        L = sum(t.values()); s.append((sum(math.log(1 + (n - d + .5) / (d + .5)) * t[w] * 2.2 / (t[w] + 1.2 * (.25 + .75 * L / avg)) for w in set(words(q)) for d in [sum(w in x for x in T)] if t[w]), -i))
    top = [-i for v, i in sorted(s, reverse=True)[:2 if new else 6] if v > 0]
    cut = lambda c: c[:160] + ("..." if len(c) > 160 else "")
    return "\n".join(f"[{i}] {cut(C[i]) if new else C[i]}" for i in top) or "no result"
if tool == "open": out = f"Question from the lawyer: is this true under the NDA? \"{J['statement']}\"\nThe NDA has {len(C)} clauses, numbered 0 to {len(C) - 1}. First clause: {C[0][:200]}"
elif tool == "find": out = find(" ".join(a))
elif tool == "read": i = int(a[0]); out = "\n".join(f"[{k}] {C[k]}" for k in range(max(0, i - 1), min(len(C), i + 2)))
elif tool == "answer": assert a[0] in ("yes", "no", "silent") and len(a) >= 2, "answer yes|no|silent CLAUSE note"; out = "sent to the lawyer"
else: sys.exit("unknown tool")
open(f"{W}/runs/{run}.jsonl", "a").write(json.dumps(dict(job=job, tool=tool, args=a, out=out)) + "\n"); print(out)
