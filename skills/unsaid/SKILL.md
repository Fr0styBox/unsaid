---
name: unsaid
description: Use when someone who ships an AI agent or LLM workflow says "test my last update with Unsaid", "did my prompt change break anything?", "what broke after the model swap", "regression test my agent", or reports that answers or tool calls changed after a prompt, model, tool or code update, often with no errors.
---

# Unsaid

Unsaid compares runs of the same jobs on the old and new version. The old version is the reference, so no one writes right answers. You do the whole job in the user's project.

Read `${CLAUDE_SKILL_DIR}/reference.md` before writing files. Keep your files in `.unsaid/`.

## Safety

- Never run the agent against real customers, money or email. Use a sandbox, dry run or stubs for every tool that writes. Ask if unsure.
- Never put keys in setup files. Use environment variables.
- Never discard uncommitted work: no stash, checkout, reset or clean. Get old code with `git worktree add`.

## Steps

1. Find the agent: entry point, prompt, model, tools.
2. Find the last change: `git status` and `git diff`, else recent `git log`. Tell the user what you picked.
3. Get 20 to 60 jobs from tests, real logs or the project's own input file. Mark invented jobs as invented, and say how many. Never invent right answers.
4. Write the wrapper and two setups, one entry for each change.
5. Each answer must be a short label. For free text, end the wrapper with a category or yes/no, and tell the user.
6. List the tools that change something for `--actions`.
7. Say the cost: jobs × 2 versions = N agent runs, plus a 2-run trial. Get a yes before any paid run.
8. Try one job on both setups (`run.py SETUP OUT J001`). Check the tool calls are logged and nothing real was touched.
9. Run old, then new, then compare. This compare runs no agent:

```bash
python .unsaid/run.py .unsaid/old.json .unsaid/old.jsonl
python .unsaid/run.py .unsaid/new.json .unsaid/new.jsonl
python "${CLAUDE_PLUGIN_ROOT}/unsaid.py" --old .unsaid/old.jsonl --new .unsaid/new.jsonl --actions refund,send_email
```

10. If nothing changed, stop and report that. Otherwise say the next cost: jobs × (1 + suspects) × repeats. If the runs cost money, get a yes. Then add:

```bash
--setup .unsaid/old.json .unsaid/new.json --run "python .unsaid/run.py {setup} {out}"
```

11. Report what Unsaid printed: counts, groups, one old/new pair, and the verdict line word for word. "Changed" does not mean "wrong"; the user judges. Open 1 or 2 changed jobs in the logs to confirm the group is real. A group that also comes back under "Change nothing" is luck. Read a few old and new replies too, and report a change that the labels cannot show, such as the tone. For "not clear yet", say so and offer `--repeats 3` with its cost. Do not revert anything unasked.

## Example

User: "did my prompt change break anything?"
You: "The last change is `prompts/system.md`, uncommitted. I found 32 jobs in `tests/` and will add none. Old and new is 64 agent runs; `send_email` is stubbed. Run them?"

## Stop and ask

- A write tool has no sandbox or stub.
- Before any paid run.
- You cannot tell which agent or which change.
- Fewer than 20 jobs exist and you would have to invent some.
- The change is outside the repo (provider model, live data) and you cannot rebuild the old side.
- The old version will not run.
