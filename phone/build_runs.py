"""Raw tau2 telecom files -> runs.pkl with what every experiment needs. usage: python build_runs.py RAW_DIR out.pkl"""
import json, pickle, re, sys
from collections import Counter
from itertools import product
G = "gpt-4.1-2025-04-14"; M = {"gpt-4.1": G, "o4-mini": "o4-mini-2025-04-16"}; I = {"steps": "telecom-workflow", "manual": "telecom"}; W = ("default", "op", "no-user", "no-user-op")
def shape(t): return " ".join(re.findall(r"[A-Za-z_]+", re.sub(r"\d+", "", str(t)))[:40])
MIX = [(m, i, w, f"{M[m]}_{I[i]}_{w}") for m, i, w in product(M, I, W)] + [("claude-3.7", "manual", "default", "claude-3-7-sonnet-20250219_telecom_default"), ("gpt-4.1-mini", "manual", "default", "gpt-4.1-mini-2025-04-14_telecom_base")]  # the last 2 are the fresh test set
if len(sys.argv) > 3:  # python build_runs.py RAW out.pkl other -> retail and airline, 4 agents each
    MIX = [(n, d, "default", f"{f}_{d}_{k}") for d in ("retail", "airline") for n, f, k in (("gpt-4.1", G, "default"), ("o4-mini", M["o4-mini"], "default"), ("claude-3.7", "claude-3-7-sonnet-20250219", "default"), ("gpt-4.1-mini", "gpt-4.1-mini-2025-04-14", "base"))]
out = []
for m, i, w, f in MIX:
    for s in json.load(open(f"{sys.argv[1]}/{f}_{G}_4trials.json", encoding="utf-8"))["simulations"]:
        ri = s.get("reward_info") or {}; A = [x for x in s["messages"] if x["role"] == "assistant"]; name = {c["id"]: (x["role"], c["name"]) for x in s["messages"] for c in (x.get("tool_calls") or [])}
        res = []
        for x in s["messages"]:
            for y in (x.get("tool_messages") or [x]) if x["role"] in ("tool", "multi_tool") else []: res.append((*name.get(y.get("id"), (y.get("requestor"), "?")), bool(y.get("error")), shape(y.get("content"))))
        calls = [(x["role"], c["name"], json.dumps(c["arguments"], sort_keys=True)) for x in s["messages"] for c in (x.get("tool_calls") or [])]
        out.append(dict(model=m, instr=i, way=w, job=str(s["task_id"]), trial=s["trial"], ok=(ri.get("reward") or 0) >= 1, faults=tuple(sorted(re.sub(r"^\[.*?\]|\[PERSONA.*$", "", str(s["task_id"])).split("|"))), issue=str(s["task_id"]).split("]")[0].strip("[") if len(sys.argv) <= 3 else i,
            calls=calls, results=res, seconds=s.get("duration") or 0, context=max([(x.get("usage") or {}).get("prompt_tokens", 0) for x in A] or [0]), end=str(s.get("termination_reason")), fresh=m not in M,
            said=[x["content"] for x in s["messages"] if x["role"] == "user" and x.get("content")], key_calls=[(a["action"].get("requestor"), a["action"]["name"], json.dumps(a["action"]["arguments"], sort_keys=True), bool(a["action_match"])) for a in (ri.get("action_checks") or [])],
            failed_env=tuple(sorted(e["env_assertion"]["func_name"] for e in (ri.get("env_assertions") or []) if not e["met"])), failed_actions=tuple(sorted(f"{a['action'].get('requestor')}:{a['action']['name']}" for a in (ri.get("action_checks") or []) if not a["action_match"])), checked=bool(ri.get("env_assertions"))))
pickle.dump(out, open(sys.argv[2], "wb")); print(len(out), "runs", "passed %.1f%%" % (100 * sum(r["ok"] for r in out) / len(out)), "with checks", sum(r["checked"] for r in out)); f = [r for r in out if not r["ok"]]
print("failed", len(f), "| different failed env checks", len({r["failed_env"] for r in f}), "| different failed actions", len({r["failed_actions"] for r in f}), "| failed runs with an empty key", sum(not r["failed_env"] and not r["failed_actions"] for r in f))
print("faults", Counter(x for r in out for x in r["faults"]).most_common(6), "| issues", Counter(r["issue"] for r in out)); print("env", Counter(x for r in f for x in r["failed_env"]).most_common(6)); print("actions", Counter(x for r in f for x in r["failed_actions"]).most_common(8)); print("example", out[5]["results"][:4])
