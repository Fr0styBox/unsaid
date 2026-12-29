"""python adapters/test_harbor.py. The fixture has the shapes of Harbor 0.32.0 (TrialResult, ATIF) and of real leaderboard trials."""
import contextlib, io, json, subprocess, sys, tempfile
from pathlib import Path
import harbor

def write(path, data): path.parent.mkdir(parents=True, exist_ok=True); path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

def traj(*calls, extra=None, next_file=None):  # 1 agent step for each call, the id-less output is what terminus-2 writes
    steps = [{"step_id": 1, "source": "user", "message": "do it"}] + [{"step_id": i + 2, "source": "agent", "message": f"note {i}", "extra": extra,
        "tool_calls": [{"tool_call_id": f"c{i}", "function_name": f, "arguments": a}], "observation": {"results": [{"content": "ok"}]}} for i, (f, a) in enumerate(calls)]
    return {"schema_version": "ATIF-v1.8", "agent": {"name": "a", "version": "1"}, "steps": steps, **({"continued_trajectory_ref": next_file} if next_file else {})}

def trial(job, name, task, at, reward=None, t=None, error=None, step_names=None, model="m", **more):
    d = job / f"{task}__{name}"
    write(d / "result.json", {"task_name": task, "started_at": at, "agent_info": {"name": "a", "model_info": {"name": model}},
        "verifier_result": None if reward is None else {"rewards": {"reward": reward}}, "exception_info": error and {"exception_type": error},
        "step_results": step_names and [{"step_name": n, "exception_info": None} for n in step_names], **more})
    if t: write(d / ("steps/s1/agent" if step_names else "agent") / "trajectory.json", t)
    return d

def read(path): return [json.loads(l) for l in open(path, encoding="utf-8")]

with tempfile.TemporaryDirectory() as tmp:
    job, out = Path(tmp) / "job", str(Path(tmp) / "out"); write(job / "result.json", {"id": "job level, not a trial"})
    d = trial(job, "zz", "fix", "2026-01-01", 1.0, traj(("bash_command", {"keystrokes": "cd x && git push origin main\n"}), next_file="trajectory.cont-1.json"))
    write(d / "agent" / "trajectory.cont-1.json", traj(("Bash", {"command": "ls"}), extra={"tool_result_is_error": True}))
    trial(job, "aa", "fix", "2026-01-02", 0.0)                                              # attempt 2 by time, not by name. No trajectory
    trial(job, "bb", "multi", "2026-01-01", 0.5, traj(("answer", {})), step_names=["s1", "s2"])
    trial(job, "cc", "crash", "2026-01-01", error="DaytonaError")
    trial(job, "dd", "none", "2026-01-01", t=traj(("exec", {"cmd": "ls"})))
    trial(job, "ee", "slow", "2026-01-01", 0.0, error="AgentTimeoutError")                  # Harbor counts this reward
    trial(job, "ff", "api", "2026-01-01", 0.0, error="ApiError", reward_valid=False)
    write(job / "gg__running" / "trial.log", "")
    with contextlib.redirect_stdout(io.StringIO()): harbor.main(str(job), out, "git_push=git push[^\n]*")
    one, two = read(out + ".1.jsonl"), read(out + ".2.jsonl")
    answers = {x["job"]: x["args"][0] for x in one if x["tool"] == "answer"}
    assert answers == {"api": "no valid reward: ApiError", "crash": "no valid reward: DaytonaError", "fix": "pass", "multi": "reward 0.5", "none": "no verifier", "slow": "fail"}, answers
    fix = [x for x in one if x["job"] == "fix"]
    assert [x["tool"] for x in fix] == ["git_push", "Bash", "answer"] and fix[0]["args"] == ["git push origin main"] and fix[0]["out"] == "ok"
    assert [x["error"] for x in fix[:2]] == [False, True] and fix[-1]["args"][2] == "note 0"
    assert [x["tool"] for x in one if x["job"] == "multi"] == ["answer_tool", "answer"]
    assert [(x["job"], x["args"][0]) for x in two] == [("fix", "fail")]
    trial(job, "hh", "other", "2026-01-01", 1.0, model="m2")
    try: harbor.main(str(job), out); raise AssertionError("2 models in 1 job must stop")
    except SystemExit as e: assert "mixes" in str(e)
    unsaid = Path(__file__).resolve().parent.parent / "unsaid.py"
    done = subprocess.run([sys.executable, str(unsaid), "--old", out + ".1.jsonl", "--new", out + ".2.jsonl", "--actions", "git_push"], capture_output=True, text=True, cwd=tmp)
    assert done.returncode == 0 and "1 answers changed" in done.stdout, done.stdout + done.stderr
print("ok")
