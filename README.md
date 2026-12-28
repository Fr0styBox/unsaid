# Unsaid

**The QA department for companies that sell legal AI.**

You ship new prompts, tools and models every week. When software fails, it crashes. When AI fails, it still sounds smart, so your dashboards stay green and your client finds out first. Unsaid reads every run, finds what broke after each update, and shows which change did it.

**[Open the live demo](https://sudarsh3301.github.io/unsaid/)**

![One of 15 changed answers. The old version found the duty to give notice in clause 36. The new version says that the NDA has no such duty.](docs/changed-answers.png)

## 60 jobs, not 60 answers

Keep a fixed set of jobs for your AI, each with a contract and a question. A normal legal test set needs a lawyer to write every right answer. This one needs only the jobs, because your old version is the reference.

1. After each update, run the same jobs on the old and the new version.
2. Unsaid compares what each version did, and groups what changed.
3. Take back 1 change at a time. Unsaid names the change that did it.

You get the cause, not only a lower score. When a client complains, add 1 job of that type, so the set grows with your product. Start with the 60 public contracts in this repository, then add your own.

## The engine: 14 signals, no words

A strong model reads what your AI *said*. Unsaid looks at what it *did*. It compares each run with 6 other runs of the same job, from your old versions or from repeats, and measures 14 differences. Did the others end the same way? What did most of them change that this one did not?

![X-ray of one phone support run. The agent fixed 3 of 4 things. The 6 other runs also turned off the VPN, so this run shows a hole. The 14 signals raise the risk from 11% to 86%. The run really failed.](docs/xray.png)

A real run. The agent fixed 3 things and stopped, with no error. All 6 other runs also turned off the VPN. The hole raises the risk from 11% to 86%, and the run really failed. [See it for legal AI and a coding agent](https://sudarsh3301.github.io/unsaid/#xray).

![The engine: logs, fingerprints, compare with 6 other runs, 14 signals, risk, your team. The answers of the team teach the 14 signals.](docs/engine.png)

**It never sees a word, a tool name or your product.** On day 1 it needs only 2 of the signals and no labels. Then your team confirms flags, and it learns to use all 14.

| Its top flags are really silent failures | Random pick | **Day 1, no labels** | **After 200 confirmed runs** | All runs confirmed |
|---|---|---|---|---|
| Phone support | 11% | **55%** | **70%** | 79% |
| Coding agents | 40% | **84%** | **95%** | 97% |
| Web shop | 26% | **91%** | **92%** | 92% |

A text model that learned on other products is close to a coin toss on a new one (AUROC 0.54). The engine reaches 0.81 on average over 5 products, with no labels.

## Why it can be your QA department

| | A QA person | A strong AI model as judge | **Unsaid** |
|---|---|---|---|
| **Scale:** 50,000 runs | 50 a day | yes | **scored in about 5 seconds, 1 processor core** |
| **Cost** for these 50,000 runs | a salary | $864 (Claude Sonnet) | **almost nothing: 160 KB on your own machine** |
| **Works on any product** | after training | yes | **5 products, 27,000 runs, about 50 agent versions** |

## What the department does

1. **Finds.** It reads the logs of the same jobs on the old and the new version, and compares what each one did.
2. **Groups.** 13 of 15 changed answers become 1 problem, not 13 tickets.
3. **Shows the cause.** You rerun the jobs with one change taken back: the prompt, a tool, the model. The change that brings the old answers back is the guilty one.
4. **Learns.** Your team confirms or rejects a flag, and the engine gets better at your product.
5. **Forgets.** Law firms ask for zero data retention. It keeps counts, not text: 912 runs became 21 KB.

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
- **Less to read.** On phone support, QA can skip 85% of the finished runs, and 99% of those are right.
- **Small on purpose.** We also tested a transformer with 149 million parameters. It added nothing to our small models.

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

```bash
python engine/engine.py
```

```text
60 answers after the update. 24 are wrong, and no run gave an error.
The engine flags 14, without an answer key:
...
11 of 14 are wrong. By chance it would be 6.
```

With your own logs:

```bash
python unsaid.py --old old.jsonl --new new.jsonl --undo "prompt=undo_prompt.jsonl" --undo "model=undo_model.jsonl"
```

The tool ranks the changed answers with the engine, highest risk first. One line for each tool call: `{"job": "J001", "tool": "find", "args": ["notice"], "out": "..."}`. The line with the tool `answer` holds the final answer as a short label, such as yes, no or a category.

## Data and next steps

The demo uses recorded runs: our own small legal agent on 60 public NDAs, and public runs of phone support and coding agents. Next: free-text answers, live traffic, and a better answer for the user while he is still in the chat.

Every test: [the engine](phone/results/E17.md), [versions](phone/results/E16.md), [single runs](phone/results/E15.md), [all results](phone/results). Run them yourself: [engine](engine/bench.py), [phone](phone/README.md), [versions](versions/README.md).

## Licence

Code: MIT. Data credits: [THIRD_PARTY.md](THIRD_PARTY.md).
