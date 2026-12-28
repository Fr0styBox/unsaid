# The phone support part

Needs numpy, scipy and scikit-learn, and the public runs of [tau2-bench](https://github.com/sierra-research/tau2-bench).

```bash
git clone https://github.com/sierra-research/tau2-bench
cd phone && mkdir data
RAW=../tau2-bench/data/tau2/results/final
python build_runs.py $RAW data/runs2.pkl            # phone support, 8,208 runs
python build_runs.py $RAW data/runs3.pkl other      # web shop and airline, 2,624 runs
python build_text.py $RAW data/text3.pkl.gz other
```

| Script | What it does | Result |
|---|---|---|
| `loop.py` | The full loop: watch, sort, explain, prove, learn, forget | [E6](results/E6.md) |
| `groups/` | Failure groups found by reading, and the code that counts them | [E9](results/E9.md) |
| `new_kind.py` | Learn a new kind of failure from 0 to 30 confirmed cases | [E10](results/E10.md) |
| `ask_again.py` | Run a job again and compare what the agent changed | [E11](results/E11.md) |
| `more_jobs.py` | Do more different jobs help? | [E12](results/E12.md) |
| `scale.py` | Who finds a rare failure first? (simulation) | [E8b](results/E8b.md) |
| `page_data.py` | Writes the phone numbers of the page (`--slots` adds the scale table) | |

[E7](results/E7.md) is a test that failed. [E13](results/E13.md) is the legal case.
