# Help desk staffing with Q-learning

When should a help desk manager move a flexible employee to the urgent queue? This project compares tabular Q-learning with a queue-length rule in a synthetic service desk. The simulator includes separate SLA targets, service times, and a reassignment delay. An employee finishes the current ticket before moving.

The validation-tuned rule had lower operating cost on both held-out workloads. During peak shifts, the learned policy left fewer Routine tickets open but missed more Urgent deadlines. Under the specified costs, the simple rule was the better choice.

| Peak test, 500 shifts | Threshold rule | Q-learning |
| --- | ---: | ---: |
| Operating cost per shift | 51.78 | 67.30 |
| Urgent SLA breaches | 19.58% | 35.52% |
| Routine SLA breaches | 31.94% | 27.18% |
| Urgent tickets open at close, mean | 2.09 | 4.11 |
| Routine tickets open at close, mean | 9.34 | 8.06 |

![Held-out SLA breaches and closing backlog by queue and demand regime](results/queue_metrics.png)

See the [report](report.md) for both test regimes, the full counts, and the controlled follow-up that varies only extra Urgent arrivals. The [main protocol](protocol.md) defines the simulator and split, and the [follow-up protocol](sensitivity.md) defines the stress test.

## Reproduce on a CPU

The simulator and experiments use the Python standard library. From the repository root:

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
