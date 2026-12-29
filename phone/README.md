# The phone support part

Needs numpy, scipy and scikit-learn, and the public runs of [tau2-bench](https://github.com/sierra-research/tau2-bench).

```bash
git clone https://github.com/sierra-research/tau2-bench
cd phone && mkdir data
RAW=../tau2-bench/data/tau2/results/final
python build_runs.py $RAW data/runs2.pkl            # phone support, 8,208 runs
python build_runs.py $RAW data/runs3.pkl other      # web shop and airline, 2,624 runs
python build_text.py $RAW data/text2.pkl.gz
python build_text.py $RAW data/text3.pkl.gz other
# only for the benchmark: vectors of a pretrained transformer (torch, transformers, about 35 minutes on a 6 GB GPU)
python read_parts.py data/text2.pkl.gz data/parts2.npz
python read_parts.py data/text3.pkl.gz data/parts3.npz
```

| Script | What it does | Result |
|---|---|---|
| `loop.py` | The full loop: watch, sort, explain, prove, learn, forget | [E6](results/E6.md) |
| `groups/` | Failure groups found by reading, and the code that counts them | [E9](results/E9.md) |
| `new_kind.py` | Learn a new kind of failure from 0 to 30 confirmed cases | [E10](results/E10.md) |
| `ask_again.py` | Run a job again and compare what the agent changed | [E11](results/E11.md) |
| `more_jobs.py` | Do more different jobs help? | [E12](results/E12.md) |
| `scale.py` | Who finds a rare failure first? (simulation) | [E8b](results/E8b.md) |
| `bench_find.py`, `bench_name.py` | The benchmark against other techniques. `judges/` has the answers of the AI judges | [E15](results/E15.md) |
| `ask_jev.py`, `bench_jev.py` | Jev as a rival, and as our reader | [E18](results/E18.md) |
| `../test_unsaid.py` | Does it blame the right change? | [E22](results/E22.md) |
| `night_data.py` | Writes the data of the control room, [night.html](../docs/night.html) | |
| `more_agents.py` | Do runs of other models help? | [E21](results/E21.md) |
| `bench_command.py` | Does the command reach the same number? | [E23](results/E23.md) |
| `page_data.py` | Writes the phone numbers of the page (`--slots` adds the scale table) | |

[E7](results/E7.md) is a test that failed. [E13](results/E13.md) is the legal case.
