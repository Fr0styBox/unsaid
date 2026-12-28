"""Unsaid: which answers did your last update break, and which change did it?

  python unsaid.py --demo
  python unsaid.py --old old.jsonl --new new.jsonl --undo "search tool=undo1.jsonl" --undo "instructions=undo2.jsonl" [--key key.json] [--save lessons.json]

A log has one line for each tool call: {"job": "J001", "tool": "find", "args": [...], "out": "..."}. The line with tool "answer" holds the answer in args[0].
An undo log is the new version with one change taken back. No answer key is needed. With a key, wrong answers are counted too."""
import argparse, collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def read(path):
    """-> {job: (answer, clause, note)} and the number of tool calls for each job"""
    answers, calls = {}, collections.Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            try:
                x = json.loads(line); calls[x["job"]] += 1
                if x["tool"] == "answer": answers[x["job"]] = (list(x["args"]) + ["", ""])[:3]
            except (ValueError, KeyError, TypeError): sys.exit(f'{path}: this line is not in the log format. Expected {{"job": "J001", "tool": "find", "args": ["notice"], "out": "..."}}, got: {line.strip()[:120]}')
    if not answers: sys.exit(f"{path}: no line with tool \"answer\"")
    return answers, calls

def check(old, new, undo, key=None):
    (O, oc), (W, nc) = read(old), read(new); jobs = sorted(set(O) & set(W)); lost = sorted(set(O) - set(W))
    groups = collections.defaultdict(list)
    for j in jobs:
        if O[j][0] != W[j][0]: groups[O[j][0], W[j][0]].append(j)
    changed = [j for v in groups.values() for j in v]; wrong = lambda A: sum(A[j][0] != key[j]["answer"] for j in jobs if j in A) if key else None
    rows = []
    for name, path in undo:
        U, uc = read(path); back = [j for j in changed if j in U and U[j][0] == O[j][0]]
        rows.append(dict(change=name, came_back=len(back), wrong=wrong(U), calls=mean(uc, jobs)))
    # guilty = taking it back restores half of the changed answers, and 1.5 times as many as the next change. If not: do not guess
    top = sorted(rows, key=lambda r: -r["came_back"]); best = top[0] if top else None
    clear = best and changed and best["came_back"] * 2 >= len(changed) and (len(top) == 1 or best["came_back"] >= 1.5 * top[1]["came_back"])
    return dict(jobs=len(jobs), no_answer=lost, calls=[mean(oc, jobs), mean(nc, jobs)], groups=groups, changed=len(changed), wrong=[wrong(O), wrong(W)], undo=rows, guilty=best["change"] if clear else None, answers=(O, W))

mean = lambda c, jobs: round(sum(c[j] for j in jobs) / max(1, len(jobs)), 1)

def report(r):
    O, W = r["answers"]; print(f"{r['jobs']} jobs. {r['changed']} answers changed. Tool calls for each job: {r['calls'][0]} -> {r['calls'][1]}.")
    if r["no_answer"]: print(f"The new version gave no answer for: {', '.join(r['no_answer'])}")
    if r["wrong"][0] is not None: print(f"Wrong answers: {r['wrong'][0]} -> {r['wrong'][1]}.")
    for (a, b), js in sorted(r["groups"].items(), key=lambda x: -len(x[1])):
        j = js[0]; print(f"\n{len(js)} x  {a} -> {b}   ({', '.join(js)})\n     {j} old: {O[j][2]}\n     {j} new: {W[j][2]}")
    if r["undo"]: print()
    for u in r["undo"]: print(f"Undo {u['change']}: {u['came_back']} of {r['changed']} answers come back" + (f", {u['wrong']} wrong" if u["wrong"] is not None else "") + f", {u['calls']} tool calls for each job")
    if r["undo"]: print(f"\nVerdict: {'take back the ' + r['guilty'] if r['guilty'] else 'not clear yet. Do not guess, run more test jobs or passes'}.")

def lessons(r):
    """What stays when the logs are deleted: counts only. No job, no question, no answer text."""
    return dict(jobs=r["jobs"], calls=r["calls"], changed={f"{a} -> {b}": len(v) for (a, b), v in r["groups"].items()}, guilty=r["guilty"], undo=[{k: u[k] for k in ("change", "came_back")} for u in r["undo"]])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--old"); p.add_argument("--new"); p.add_argument("--undo", action="append", default=[], metavar="NAME=LOG"); p.add_argument("--key"); p.add_argument("--save"); p.add_argument("--demo", action="store_true"); a = p.parse_args()
    if a.demo:
        d = os.path.join(HERE, "nda_agent", "runs", "").replace("\\", "/"); a.old, a.new, a.key = d + "before.jsonl", d + "after_2.jsonl", HERE + "/nda_agent/key.json"; a.undo = ["search tool=" + d + "undo_search.jsonl", "instructions=" + d + "undo_instructions.jsonl"]
    if not (a.old and a.new): p.error("give --old and --new, or --demo")
    if any("=" not in u for u in a.undo): p.error("--undo needs NAME=LOG")
    r = check(a.old, a.new, [u.split("=", 1) for u in a.undo], json.load(open(a.key, encoding="utf-8")) if a.key else None); report(r)
    if a.save: json.dump(lessons(r), open(a.save, "w", encoding="utf-8"), indent=1); print(f"\nSaved counts only: {a.save}")
