"""Full text of every run, in the same order as build_runs.py. usage: python build_text.py RAW_DIR out.pkl.gz [other]"""
import gzip, json, pickle, sys
G = "gpt-4.1-2025-04-14"; O = "o4-mini-2025-04-16"; C = "claude-3-7-sonnet-20250219"; S = "gpt-4.1-mini-2025-04-14"
F = [f"{m}_{i}_{w}" for m in (G, O) for i in ("telecom-workflow", "telecom") for w in ("default", "op", "no-user", "no-user-op")] + [f"{C}_telecom_default", f"{S}_telecom_base"]
if len(sys.argv) > 3: F = [f"{f}_{d}_{k}" for d in ("retail", "airline") for f, k in ((G, "default"), (O, "default"), (C, "default"), (S, "base"))]
out = []
for f in F:
    for s in json.load(open(f"{sys.argv[1]}/{f}_{G}_4trials.json", encoding="utf-8"))["simulations"]:
        t = []
        for m in s["messages"]:
            if m["role"] in ("user", "assistant"):
                w = "CUSTOMER" if m["role"] == "user" else "AGENT"
                if m.get("content"): t.append((w, m["content"]))
                for c in m.get("tool_calls") or []: t.append((w + " CALLS " + c["name"], json.dumps(c["arguments"])))
            else:
                for x in m.get("tool_messages") or [m]: t.append(("ERROR" if x.get("error") else "RESULT", str(x.get("content"))))
        out.append((str(s["task_id"]), s["trial"], t))
pickle.dump(out, gzip.open(sys.argv[2], "wb", 6)); print(len(out))
