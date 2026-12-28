# Unsaid

**Your AI got an update. No errors, no complaints. Which answers are wrong now, and which change did it?**

Unsaid is QA for teams that ship AI agents, built around one case: a legal AI company that checks NDAs for lawyers. It runs your test jobs on the old and on the new version, reads every trace, groups the answers that changed, and finds the guilty change by undoing one change at a time.

![One of 15 changed answers. The old version found the duty to give notice in clause 36. The new version says that the NDA has no such duty.](docs/changed-answers.png)

## Try it

No installation. Python 3.9 or newer.

```bash
python unsaid.py --demo
```

```text
60 jobs. 15 answers changed. Tool calls for each job: 9.7 -> 5.5.
Wrong answers: 14 -> 24.
...
Undo search tool: 6 of 15 answers come back, 23 wrong, 4.3 tool calls for each job
Undo instructions: 11 of 15 answers come back, 16 wrong, 9.4 tool calls for each job

Verdict: take back the instructions.
```

To see the same case as a page, open `docs/index.html` in a browser.

With your own logs:

```bash
python unsaid.py --old old.jsonl --new new.jsonl --undo "prompt=undo_prompt.jsonl" --undo "model=undo_model.jsonl"
```

A log has 1 line for each tool call: `{"job": "J001", "tool": "find", "args": ["notice"], "out": "..."}`. The line with the tool `answer` holds the final answer. An answer key is optional.

## What it found

**A legal AI.** A small agent (Claude Haiku) answered 60 questions about 60 public NDAs, 7 times. The update had 2 changes: a cheaper search tool and the instruction "be quick".

![Wrong answers out of 60: before 14, after 22, undo the search tool 23, undo the instructions 16.](docs/cause.png)

- Wrong answers went from 14 to 22 of 60 (average of 4 passes). No run gave an error.
- Most wrong answers say "the NDA does not say", although it does.
- Keep the cheap search tool. Remove the new instructions.
- Comparing with the old version flagged about 13 of 60 answers. 83% of the flags were right, and they covered half of the wrong answers.

**A phone support agent** (public tau2-bench runs). After an update, the agent asked customers to pay a bill that they did not ask about: 0 of 456 runs before, 175 after. 55 of those runs passed the official test.

## Benchmark

The same runs for every method, on jobs that the trained models never saw.

| Task | Monitoring or simple rule | Pretrained transformer | Claude Sonnet as judge | **Unsaid** |
|---|---|---|---|---|
| Legal AI: wrong answers caught, of 24 | 3 | | 8 | **13** |
| Shop and airline: right flags in the top 10% | 40% | 62% | | **86%** |
| Phone: names the missed problem first, 2,214 failed runs | 58% | 80% | | **84%** |
| The same, on the 43 runs that Sonnet read | 77% | 81% | **88%** | 84% |

- Unsaid compares: with the old version (legal) or with 3 more runs of the job (shop and airline). That costs more agent runs.
- The model that names the problem is about 2 MB and reads about 1,500 traces a second on 1 processor core. Its labels are free: the steps that passing runs took and the failed run did not.
- A larger pretrained model did not make our system better.

All rows are in [E15](phone/results/E15.md).

## How it works

1. **Read** every trace of the test jobs, on both versions.
2. **Tag** what is not as before, for example fewer tool calls.
3. **Group** the answers that changed in the same way.
4. **Undo** each change alone and run the jobs again. If no change is clearly ahead, it says "do not guess".
5. **Learn** the new kind of failure. *Early: tested on phone support data only.*
6. **Forget.** `--save` keeps counts only: no job, no question, no answer text.

## Limits

- The legal agent is ours, and we chose the 2 changes. It is not the product of any company.
- 60 jobs is a small test. Without an answer key, the verdict was right in 2 of 4 passes and "not clear" in the other 2. We set that rule after we saw these passes.
- If the old and the new version make the same mistake, comparing them shows nothing. In 11 of 60 jobs the new version was wrong in the same way in all 4 passes.
- The runs in this repository are recorded.

All results, also the ones that failed, are in [`phone/results`](phone/results). Data credits are in [THIRD_PARTY.md](THIRD_PARTY.md). To run the phone support part, see [phone/README.md](phone/README.md).

## Licence

Code: MIT. The contract texts have their own licence, see [THIRD_PARTY.md](THIRD_PARTY.md).
