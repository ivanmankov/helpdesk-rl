# Does tabular Q-learning help staff a two-queue help desk?

Every 30 minutes during an 8-hour shift, a help desk lead has to decide where to place one flexible support agent: on the Urgent queue or on the Routine queue. Moving helps when urgent tickets pile up. Switching also burns time. I wanted to see if tabular Q-learning could handle that timing better than a plain queue-length cutoff, so I built a synthetic shift simulator and put both controllers on the exact same test traffic.

## Setup and policy selection

Each queue has one permanent agent plus the shared flexible agent, who starts the shift on Routine and must finish any active ticket before spending 10 minutes in transfer. Urgent tickets carry a 60-minute SLA with a 20-minute mean service time, while Routine tickets have a 120-minute SLA and take 25 minutes on average. All assumptions, cost weights, and state bins were locked in [protocol.md](protocol.md) before training started.

First I ran an isolated 80-shift peak pilot. Total incoming work averaged 99.6% of nominal staff minutes, and 45 of the 80 shifts stayed inside total capacity, so arrival timing and agent placement drove missed deadlines even when enough staff minutes existed. A rough cutoff of three left 2.56 Urgent and 8.00 Routine tickets open at close on average ([pilot output](results/pilot.json), [verification](results/verification.json)).

Next I trained five Q-learning runs on 6,000 regular shifts each and scored them alongside thirteen baseline thresholds (0 through 12) on the same regular and peak validation shifts. Seed 7 won among the RL runs at 51.35 cost units per shift. The winning baseline threshold was 1, meaning the flexible agent targets Urgent whenever even a single Urgent ticket waits, and it scored 40.64 on validation ([selection scores](results/results.json)). Both frozen policies then ran on 500 fresh regular shifts and 500 fresh peak shifts with identical ticket arrival times and service durations.

## Held-out test results

SLA breach rates cover only tickets whose deadline falls before the shift closes, whereas closing backlog counts every ticket still waiting or in service at minute 480 even if its deadline is later. Mean wait runs from arrival until service starts, or until closing if the ticket never gets picked up.

| Demand | Method | Queue | SLA breaches out of eligible tickets | Open at close, total (mean per shift) | Mean wait, min |
| --- | --- | --- | ---: | ---: | ---: |
| Regular | Threshold rule | Urgent | 890 / 12,619 (7.05%) | 795 (1.59) | 14.04 |
| Regular | Q-learning | Urgent | 2,210 / 12,619 (17.51%) | 1,169 (2.34) | 21.02 |
| Regular | Threshold rule | Routine | 2,034 / 10,993 (18.50%) | 2,897 (5.79) | 48.08 |
| Regular | Q-learning | Routine | 1,692 / 10,993 (15.39%) | 2,605 (5.21) | 47.45 |
| Peak | Threshold rule | Urgent | 2,917 / 14,897 (19.58%) | 1,043 (2.09) | 22.97 |
| Peak | Q-learning | Urgent | 5,291 / 14,897 (35.52%) | 2,057 (4.11) | 35.13 |
| Peak | Threshold rule | Routine | 3,899 / 12,208 (31.94%) | 4,670 (9.34) | 65.99 |
| Peak | Q-learning | Routine | 3,318 / 12,208 (27.18%) | 4,029 (8.06) | 61.63 |

Per-shift records sit in [results/test_shifts.json](results/test_shifts.json).

![SLA breaches and closing backlog, separated by queue and demand regime](results/queue_metrics.png)

| Demand | Threshold cost | Q-learning cost | Extra cost for Q-learning, paired 95% interval | Transfers per shift, threshold vs Q-learning |
| --- | ---: | ---: | ---: | ---: |
| Regular | 26.89 | 35.39 | +8.51 (+7.27 to +9.82) | 6.88 vs 7.22 |
| Peak | 51.78 | 67.30 | +15.52 (+13.88 to +17.13) | 5.59 vs 7.07 |

The threshold won by a wide margin. Bootstrap intervals pair both policies on the same test shifts, so they capture shift-to-shift sampling noise given the two frozen controllers. Every one of the five training seeds lost to the threshold on both workloads, with peak Q-learning costs landing between 66.30 and 70.07 units per shift ([aggregate results](results/results.json)).

## Stress test on Urgent demand

In the main test, regular and peak regimes differ in both surge length and intensity across both queues. Only one knob moved here. I took 500 brand-new regular base shifts, kept Routine arrivals untouched, and injected extra Urgent tickets from minute 180 to minute 300 using one thinned Poisson stream so higher rates kept every lower-rate ticket intact. Neither policy was retrained ([stress-test protocol](sensitivity.md)).

| Added Urgent arrivals per half-hour | Threshold cost | Q-learning cost | Extra Q-learning cost, paired 95% interval | Urgent breach rate, rule vs Q-learning | Routine breach rate, rule vs Q-learning |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 28.63 | 37.15 | +8.52 (+7.20 to +9.89) | 7.71% vs 17.93% | 19.99% vs 18.04% |
| 0.6 | 36.52 | 48.81 | +12.29 (+10.65 to +13.96) | 12.92% vs 26.44% | 23.62% vs 19.96% |
| 1.2 | 48.37 | 62.49 | +14.13 (+12.41 to +15.87) | 21.58% vs 35.53% | 25.98% vs 21.35% |
| 1.8 | 62.94 | 77.88 | +14.93 (+13.29 to +16.73) | 31.32% vs 44.60% | 28.06% vs 22.35% |

At +1.8 Urgent tickets per half-hour, mean open Urgent tickets at close jumped from 2.49 under the rule to 4.81 under Q-learning, while open Routine tickets fell from 8.04 to 6.80 ([stress-test results](results/sensitivity.json)). Paired intervals apply within each level. The widening gap across levels is descriptive.

## Why Q-learning fell behind

Under the chosen SLA weights (3 per Urgent breach against 1 per Routine breach), the validation-tuned threshold is clearly the stronger policy. On peak shifts Q-learning trimmed Routine breaches by 4.76 percentage points and left 1.28 fewer Routine tickets open at close, yet that modest Routine gain came at the cost of 15.94 extra percentage points of Urgent breaches and 2.03 extra open Urgent tickets. Total closing backlog climbed from 11.43 to 12.17 tickets per peak shift. Q-learning also triggered extra transfers (7.07 against 5.59 on peak shifts), though the heavy Urgent breach penalty explains most of the 15.52-unit gap.

Two design choices in my setup likely hurt the tabular agent, and I did not separate their effects here. First, training ran only on regular shifts while evaluation included heavier surges. Second, binning queue sizes and oldest waiting ages hides remaining service times and how many tickets sit minutes away from missing SLA, leaving different shift states mapped to the same table row. Before testing anything like this on a real support team, I would calibrate arrivals and SLA costs from actual desk logs, train on mixed demand levels, and pass continuous state features (including residual service time) into a function approximator evaluated on fresh held-out shifts.
