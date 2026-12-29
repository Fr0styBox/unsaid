"""Harbor job folder -> Unsaid logs, 1 file for each attempt (OUT_PREFIX.1.jsonl, .2 ...).
  python adapters/harbor.py JOB_DIR OUT_PREFIX [NAME=REGEX ...]
NAME=REGEX renames a matching shell command, so --actions NAME can watch it: git_push="git push[^;&|\\n]*"
"""
import collections, json, re, sys
from pathlib import Path

def load(path):  # a killed trial can leave an empty or cut file
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError): return None

def flat(v):  # ATIF 1.6+ allows a list of parts in place of a string
    return " ".join(p.get("text") or "" for p in v) if isinstance(v, list) else v if isinstance(v, str) else json.dumps(v or "")

def steps(folder):  # a long run goes on in more files, and subagents are embedded
    name, seen = "trajectory.json", set()
    while name and name not in seen and (t := load(folder / name)):
        seen.add(name); todo = [t]
        for x in todo: todo += x.get("subagent_trajectories") or []; yield from (s for s in x.get("steps", []) if not s.get("is_copied_context"))
        name = Path(t.get("continued_trajectory_ref") or "").name  # the agent wrote this: stay in the folder

def verdict(r):  # -> answer, error. The reward is the answer: a coding task has no short final answer
    errors = [e["exception_type"] for e in [r.get("exception_info"), *(s.get("exception_info") for s in r.get("step_results") or [])] if e]
    rewards = (r.get("verifier_result") or {}).get("rewards"); error = ", ".join(errors)
    if errors and (not rewards or r.get("reward_valid") is False): return "no valid reward: " + error, error  # not the same as "fail"
    if not rewards: return "no verifier", error
    if len(rewards) > 1 and "reward" not in rewards: return ", ".join(f"{k}={v:.1f}" for k, v in sorted(rewards.items())), error
    v = rewards.get("reward", next(iter(rewards.values())))
    return "pass" if v == 1 else "fail" if v == 0 else f"reward {v:.1f}", error  # 1 decimal: small score noise is not a change

def lines(trial, r, rules):
    job, note = r["task_name"], ""
    for folder in [trial / "steps" / Path(s["step_name"]).name / "agent" for s in r.get("step_results") or []] or [trial / "agent"]:
        for s in steps(folder):
            if s.get("source") == "agent": note = flat(s.get("message")) or note
            calls, results = s.get("tool_calls") or [], (s.get("observation") or {}).get("results") or []
            for i, c in enumerate(calls):
                out = [x for x in results if x.get("source_call_id") == c["tool_call_id"]]
                if not out and i == len(calls) - 1: out = [x for x in results if not x.get("source_call_id")]  # terminus-2: 1 output for the batch, no id
                tool, args = c["function_name"], c.get("arguments") or {}
                command = flat(args.get("command") or args.get("cmd") or args.get("keystrokes") or ""); args = [args]
                for name, rx in rules:  # exact commands differ on each run; the matched part is what counts
                    hit = [m.group(0).strip() for m in rx.finditer(command)]
                    if hit: tool, args = name, hit; break
                flags = [x.get("extra") for x in out] + [s.get("extra") if len(calls) == 1 else None]  # claude-code flags the step
                bad = any(e.get("is_error") or e.get("tool_result_is_error") for e in flags if e)
                yield dict(job=job, tool="answer_tool" if tool == "answer" else tool, args=args, out=" ".join(flat(x.get("content")) for x in out)[:200], error=bad)
    answer, error = verdict(r)  # last line: Unsaid takes it as the answer, and shows note next to a change
    yield dict(job=job, tool="answer", args=[answer, "", note[:200]], out="", error=error)

def main(job_dir, prefix, *rules):
    rules = [(n, re.compile(x)) for n, x in (v.split("=", 1) for v in rules)]
    tasks, agents, skipped, bare = collections.defaultdict(list), set(), 0, 0
    for trial in sorted(p for p in Path(job_dir).iterdir() if p.is_dir()):
        r = load(trial / "result.json")
        if not r or "task_name" not in r: skipped += 1; continue  # still running, or killed before the end
        tasks[r["task_name"]].append((r.get("started_at") or "", trial.name, trial, r))
        a = r.get("agent_info") or {}; agents.add(f"{a.get('name')} {(a.get('model_info') or {}).get('name')}")
    if not tasks: sys.exit(f"{job_dir}: no trial folder with a result.json")
    if len(agents) > 1: sys.exit(f"{job_dir} mixes agents or models, which would mix up attempts: {', '.join(sorted(agents))}")
    for n in range(max(map(len, tasks.values()))):
        with open(f"{prefix}.{n + 1}.jsonl", "w", encoding="utf-8") as f:
            for task, tries in sorted(tasks.items()):
                if n < len(tries):
                    log = list(lines(*sorted(tries, key=lambda t: t[:2])[n][2:], rules)); bare += len(log) == 1
                    f.writelines(json.dumps(x) + "\n" for x in log)
        print(f"{prefix}.{n + 1}.jsonl")
    print(f"{len(tasks)} tasks. {skipped} folders skipped (no result.json). {bare} attempts with no tool calls (no agent/trajectory.json?).", file=sys.stderr)

if __name__ == "__main__":
    if len(sys.argv) < 3 or any("=" not in v for v in sys.argv[3:]): sys.exit(__doc__)
    main(*sys.argv[1:])
