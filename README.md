# Help desk staffing with Q-learning

I built a small discrete-time simulator to test whether tabular Q-learning can beat a simple queue-length rule when moving one flexible support agent between an Urgent queue and a Routine queue. It lost. On regular shifts and on peak shifts, a validation-tuned threshold spent less total operating cost than any of the five trained Q-learning seeds.

Every 30 minutes the controller picks a target queue for the flexible agent, who finishes the ticket already in hand and then sits out a 10-minute handover before taking the oldest waiting ticket on the other side. Q-learning cleared slightly more Routine tickets when demand spiked, yet it gave up far too many Urgent SLA deadlines to come out ahead under the fixed penalty weights.

| Peak test, 500 shifts | Threshold rule | Q-learning |
| --- | ---: | ---: |
| Operating cost per shift | 51.78 | 67.30 |
| Urgent SLA breaches | 19.58% | 35.52% |
| Routine SLA breaches | 31.94% | 27.18% |
| Urgent tickets open at close, mean | 2.09 | 4.11 |
| Routine tickets open at close, mean | 9.34 | 8.06 |

![Held-out SLA breaches and closing backlog by queue and demand regime](results/queue_metrics.png)

Full write-up in [report.md](report.md), simulator rules in [protocol.md](protocol.md), and the extra arrival stress test in [sensitivity.md](sensitivity.md).

## Running it locally

Everything except the chart uses only the Python standard library. Run the tests and experiments from the repository root:

```sh
python3 -m unittest -v
python3 experiment.py --pilot
python3 experiment.py
python3 sensitivity.py
```

Seeds are pinned inside the scripts, so re-running them overwrites the JSON artifacts under `results/` with the same numbers recorded on Python 3.15.2 (Apple Silicon). The stress test reads the saved Q-table and baseline threshold directly without retraining.

To redraw the PNG chart:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-plot.txt
.venv/bin/python plot.py
```

## Repo layout

| File | What it holds |
| --- | --- |
| `helpdesk.py` | Shift simulator, Poisson ticket arrivals, FIFO queues, SLA tracking, transfer delay |
| `experiment.py` | Pilot run, 5-seed Q-learning training, validation selection, held-out comparison |
| `sensitivity.py` | Frozen-policy stress test sweeping extra Urgent arrival intensity |
| `test_helpdesk.py` | Unit tests for SLA deadlines, transfer timing, closing backlog, state bins |
| [`results/results.json`](results/results.json) | Validation scores, test summaries, seed sensitivity, source file hashes |
| [`results/test_shifts.json`](results/test_shifts.json) | Per-shift paired outcomes for the 500 regular and 500 peak test shifts |
| [`results/selected_q.json`](results/selected_q.json) | Validation-selected Q-table (seed 7) |
| [`results/sensitivity.json`](results/sensitivity.json) | Stress-test metrics across the four Urgent arrival rates |
