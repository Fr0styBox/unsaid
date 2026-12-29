# Unsaid: files you write

All in `.unsaid/`. First write `.unsaid/.gitignore` containing `*`: logs may hold customer data.

## Old version

- Change not committed: `git worktree add .unsaid/old HEAD`
- Change committed: `git worktree add .unsaid/old <commit before the change>`

A worktree has no untracked files (`.env`, local data). Pass keys as environment variables. When done: `git worktree remove .unsaid/old`.

## Setups

Flat JSON. Each entry that differs is 1 suspect, taken back alone. Give each separate change its own entry:

```json
old.json  {"prompt": ".unsaid/old/prompts/system.md", "model": "model-a", "tools": ".unsaid/old/tools.py"}
new.json  {"prompt": "prompts/system.md", "model": "model-b", "tools": "tools.py"}
```

- Unsaid compares the values, not file contents. An old file needs a different path from the new one.
- The wrapper must load everything from the setup. An entry it ignores can never be blamed.
- A change you cannot mix (old prompt with new code will not run) goes in 1 entry, such as `"code"`.

## Wrapper `.unsaid/run.py`

Unsaid runs it as `python .unsaid/run.py SETUP OUT`, without a shell (no `VAR=x` prefix, no `&&`).

```python
import json, os, sys
sys.path[0] = os.getcwd()  # or this file hides a run.py of the project
setup = json.load(open(sys.argv[1]))
jobs = json.load(open(".unsaid/jobs.json"))  # [{"id": "J001", "input": "text or object", "source": "logs|tests|invented"}]

only = sys.argv[3:]        # optional job ids, for a trial

def run_job(job_input, setup, log):
    """Build the agent from `setup` and run it in the sandbox.
    Call log(tool, args, out, error=False) for each tool call. Return a short label."""
    raise NotImplementedError

with open(sys.argv[2], "w") as f:  # "w": a fresh log each time
    for job in [x for x in jobs if not only or x["id"] in only]:
        def log(tool, args, out="", error=False):
            f.write(json.dumps(dict(job=job["id"], tool=tool, args=args, out=str(out), error=error)) + "\n")
        log("answer", [run_job(job["input"], setup, log)])  # exactly 1 per job, last
```

- A stubbed write tool returns a normal success. A call logged with `error` counts as not done.
- Remove timestamps and random ids from the args of write tools, or every job looks changed.
- The agent finishes with no answer: return `"no_answer"`. The API or sandbox fails: let the script crash, so Unsaid does not score it.
- Free text: make the label with a code rule (the final tool, a status field). A model classifier adds cost and noise; say so if you use one.
- `answer` args may be `[label, note]`. The note is shown in the report.

## Unsaid options

| Option | Use |
|---|---|
| `--actions a,b` | Tools that change something: their calls and args are compared |
| `--repeats 3` | Runs each undo test 3 times |
| `--also log` | Same jobs by another model: better ranking |
| `--wrong J003 --right J005` | The user confirms flags |

Use `python3` if `python` is missing (in the `--run` string too). Use the project's own interpreter for the wrapper.
