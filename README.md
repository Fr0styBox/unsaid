# Unsaid

**Your AI got an update. No errors, no complaints. What broke, and which change did it?**

When software fails, it crashes. When AI fails, it still sounds smart. Unsaid is QA for everything you build with AI: agents, workflows, and the prompts, tools and models inside them. After each change it finds the failures that nobody reports, and shows which change caused them.

**[Open the live demo](https://sudarsh3301.github.io/unsaid/)**

![One of 15 changed answers. The old version found the duty to give notice in clause 36. The new version says that the NDA has no such duty.](docs/changed-answers.png)

## What it does

1. **Finds.** It reads the logs of the same jobs on the old and the new version, and compares what each one did.
2. **Groups.** 13 of 15 changed answers become 1 problem, not 13 tickets.
3. **Shows the cause.** You rerun the jobs with one change taken back: the prompt, a tool, the model. The change that brings the old answers back is the guilty one.
4. **Learns.** You confirm a new kind of failure once. After 10 cases it finds 60% of the next ones ([phone support test](phone/results/E10.md)).
5. **Forgets.** It keeps counts, not text. 912 runs became 21 KB.

## What it found

**A legal AI.** An update brought a cheaper search tool and the instruction "be quick". Wrong answers went from 14 to 22 of 60 (average of 4 runs), with no error. The cheap tool was fine. "Be quick" did it.

![Wrong answers out of 60: before 14, after 22, undo the search tool 23, undo the instructions 16.](docs/cause.png)

**A phone support agent.** After an update it asked customers to pay a bill that they never asked about: 0 of 456 runs before, 175 after. 55 of those runs passed the official test. This failure was on no list.

## Results

| | Simple signals | AI judge (Claude Sonnet) | **Unsaid** |
|---|---|---|---|
| Names the better of 2 versions, coding agents ([AppWorld](https://appworld.dev)) | 55% to 91% | | **97%** |
| Names the better of 2 versions, phone support ([tau2-bench](https://github.com/sierra-research/tau2-bench)) | 56% to 92% | | **94%** |
| Wrong legal answers found, of 24 | 3 | 8 | **13** |

- **No answer key and no AI judge.** Right results repeat across versions more often than wrong ones, and 3 versions are enough to start.
- **Less to read.** On phone support, QA can skip 85% of the runs, and 99% of those are right.
- **Small.** The model that names a problem is 2 MB and reads 1,500 runs a second on 1 processor core. A transformer with 149 million parameters did not do better.

## Try it

Python 3.9 or newer, nothing to install.

```bash
python unsaid.py --demo
```

```text
60 jobs. 15 answers changed. Tool calls for each job: 9.7 -> 5.5.
Wrong answers: 14 -> 24.
...
Verdict: take back the instructions.
```

With your own logs:

```bash
python unsaid.py --old old.jsonl --new new.jsonl --undo "prompt=undo_prompt.jsonl" --undo "model=undo_model.jsonl"
```

One line for each tool call: `{"job": "J001", "tool": "find", "args": ["notice"], "out": "..."}`. The line with the tool `answer` holds the final answer as a short label, such as yes, no or a category.

## Data and next steps

The demo uses recorded runs: our own small legal agent on 60 public NDAs, and public runs of phone support and coding agents. Next: free-text answers, live traffic, and a better answer for the user while he is still in the chat.

Every test: [versions](phone/results/E16.md), [single runs](phone/results/E15.md), [all results](phone/results). Run them yourself: [phone](phone/README.md), [versions](versions/README.md).

## Licence

Code: MIT. Data credits: [THIRD_PARTY.md](THIRD_PARTY.md).
