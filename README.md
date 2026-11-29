# Help desk staffing with Q-learning

A simulated help desk has separate queues for urgent and routine tickets. Every 30 minutes, one employee can be reassigned. They finish their current ticket first, then spend 10 minutes switching queues. The experiment compares tabular Q-learning with a queue-length rule.

The threshold rule cost less on both test workloads. During peak shifts, Q-learning left fewer routine tickets open but missed more urgent deadlines.

| Peak test, 500 shifts | Threshold rule | Q-learning |
| --- | ---: | ---: |
| Operating cost per shift | 51.78 | 67.30 |
| Urgent SLA breaches | 19.58% | 35.52% |
| Routine SLA breaches | 31.94% | 27.18% |
| Urgent tickets open at close, mean | 2.09 | 4.11 |
| Routine tickets open at close, mean | 9.34 | 8.06 |

![Held-out SLA breaches and closing backlog by queue and demand regime](results/queue_metrics.png)

[Full results](report.md) · [Simulator and evaluation protocol](protocol.md) · [Urgent-demand stress test](sensitivity.md)

## Reproduce on a CPU

The simulator and experiments use the Python standard library. Run these commands from the repository root.

```sh
python3 -m unittest -v
python3 experiment.py --pilot
python3 experiment.py
python3 sensitivity.py
```

The experiments use fixed seeds and save validation scores, the selected Q-table, and results by test shift. The stress test loads the selected policies without retraining. Reference outputs were generated with Python 3.15.2 on Apple Silicon.

To regenerate the figure, create a Python environment with Matplotlib:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-plot.txt
.venv/bin/python plot.py
```

## Files

| File | Content |
| --- | --- |
| `helpdesk.py` | Synthetic ticket arrivals, queue discipline, SLA, and staff transfers |
| `experiment.py` | Training, validation, threshold selection, and the held-out comparison |
| `sensitivity.py` | Controlled stress test with the frozen policies |
| `test_helpdesk.py` | Tests for SLA boundaries, transfer timing, backlog, and observation bins |
| [`results/results.json`](results/results.json) | Validation scores, test summaries, seed sensitivity, and source hashes |
| [`results/test_shifts.json`](results/test_shifts.json) | Paired results per test shift |
| [`results/selected_q.json`](results/selected_q.json) | Q-table selected by validation cost |
| [`results/sensitivity.json`](results/sensitivity.json) | Results by added Urgent arrival rate |
