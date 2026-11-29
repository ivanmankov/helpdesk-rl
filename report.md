# Should a help desk reassign staff using Q-learning?

A help desk manager must decide every 30 minutes how to allocate one flexible employee. Moving the employee to Urgent may prevent missed deadlines, while Routine tickets keep arriving. A move also costs working time. The experiment asks whether a tabular policy makes this trade-off better than a queue-length rule.

## Model and evaluation

The simulator runs an eight-hour shift with synthetic arrivals. Each queue has one dedicated employee. SLA is 60 minutes for Urgent and 120 minutes for Routine. Mean service time is 20 and 25 minutes respectively. A flexible employee finishes their ticket before moving and then spends ten minutes on the transfer. The Q-table observes discretized queue lengths and oldest waiting times, the flexible employee's status and assignment, and time of day. The full assumptions and bin boundaries were fixed before training. [Protocol](protocol.md)

I used an independent pilot with 80 peak shifts. Aggregate service demand averaged 99.6% of total staffed minutes, and 45 shifts were within total nominal capacity. Meeting every deadline also depends on when work arrives and whether the employee is in the right queue. A simple threshold of three left an average of 2.56 Urgent and 8.00 Routine tickets open during the pilot. The mix exposed a capacity trade-off before the main comparison. [Pilot output](results/pilot.json) · [Verification](results/verification.json)

I trained five policies on 6,000 regular shifts each and selected seed 7 by validation cost. I also compared thirteen baseline thresholds on the same validation shifts. The chosen rule moves the flexible employee toward Urgent as soon as at least one Urgent ticket waits, subject to finishing their current work and the transfer delay. Validation cost was 40.64 units per shift for the chosen rule and 51.35 for the selected Q-learning policy. Each of the two test regimes contains 500 new shifts. Both policies see identical arrival and service requirements on each shift. [Selection scores](results/results.json)

## Test results

SLA rates cover tickets due by closing. A ticket still open when its SLA expires counts as a breach. Backlog includes tickets still waiting or in service at close, including tickets due later. Mean wait measures time to service start or to closing if the ticket is still waiting.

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

[Shift-level output](results/test_shifts.json)

![SLA breaches and closing backlog, separated by queue and demand regime](results/queue_metrics.png)

| Demand | Threshold cost | Q-learning cost | Extra cost for Q-learning, paired 95% interval | Transfers per shift, threshold → Q-learning |
| --- | ---: | ---: | ---: | ---: |
| Regular | 26.89 | 35.39 | +8.51 (+7.27 to +9.82) | 6.88 → 7.22 |
| Peak | 51.78 | 67.30 | +15.52 (+13.88 to +17.13) | 5.59 → 7.07 |

Intervals bootstrap the same test shifts for both selected policies. They measure uncertainty over test shifts, conditional on these policies. All five training seeds cost more than the threshold rule on both regimes. Peak Q-learning costs ranged from 66.30 to 70.07 units per shift. [Aggregate results](results/results.json)

## Controlled follow-up

The main test compares two realistic traffic regimes, which differ in both intensity and duration. To isolate a single factor, I held the policies and each base shift fixed and added only Urgent arrivals during a two-hour window. The higher levels contain all lower-level tickets; Routine demand is identical across levels. Each level uses the same 500 new base shifts. [Follow-up protocol](sensitivity.md)

| Added Urgent arrivals per half-hour | Threshold cost | Q-learning cost | Extra Q-learning cost, paired 95% interval | Urgent breach rate, rule → Q-learning | Routine breach rate, rule → Q-learning |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.0 | 28.63 | 37.15 | +8.52 (+7.20 to +9.89) | 7.71% → 17.93% | 19.99% → 18.04% |
| 0.6 | 36.52 | 48.81 | +12.29 (+10.65 to +13.96) | 12.92% → 26.44% | 23.62% → 19.96% |
| 1.2 | 48.37 | 62.49 | +14.13 (+12.41 to +15.87) | 21.58% → 35.53% | 25.98% → 21.35% |
| 1.8 | 62.94 | 77.88 | +14.93 (+13.29 to +16.73) | 31.32% → 44.60% | 28.06% → 22.35% |

At the highest added rate, the average number of open Urgent tickets rose from 2.49 for the rule to 4.81 for Q-learning, while open Routine tickets fell from 8.04 to 6.80. The cost gap widened across the tested levels. The intervals compare the policies within each level. The trend across levels is descriptive. [Follow-up results](results/sensitivity.json)

## Interpretation

The validation-tuned threshold is the better operating policy under the cost assumptions tested. On peak days the learned policy reduced Routine breaches by 4.76 percentage points and left 1.28 fewer Routine tickets open per shift. At the same time, it increased Urgent breaches by 15.94 points and left 2.03 more Urgent tickets open. Total closing backlog increased from 11.43 to 12.17 tickets per peak shift. More frequent transfers are visible in the results, but the extra Urgent breaches account for most of the cost difference.

These results apply to the synthetic queues and the specified SLA weights. Training used regular demand, and the compact Q-state loses information about service time remaining and how close individual tickets are to their deadlines. Those limits could explain some of the difference. The experiment did not isolate their effects. A follow-up could train on a mix of demand levels and include residual service time, then evaluate on a new, untouched set of peak shifts.
