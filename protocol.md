# Adaptive staffing protocol

This protocol fixes the simulator rules, state representation, and evaluation split before training starts. I want to check whether tabular Q-learning lowers total shift cost relative to a simple queue-length cutoff without dumping Routine work into closing backlog during Urgent surges.

## Simulator rules

| Parameter | Fixed rule |
| --- | --- |
| Shift and decisions | One 8-hour shift (480 minutes), empty queues at minute 0, 5-minute ticks. Controller acts every 30 minutes. |
| Staffing | One permanent agent on Urgent, one on Routine, plus one flexible agent starting on Routine. All agents work at identical speeds within a queue. |
| Queue discipline | First come, first served inside each queue. Tickets never abandon and never move between queues. |
| SLA | 60 minutes from arrival to completion for Urgent, 120 minutes for Routine. Finishing right on the deadline counts as met. |
| Service time | Drawn independently in 5-minute steps, uniform over 10 to 30 minutes for Urgent (mean 20) and 15 to 35 for Routine (mean 25). |
| Flexible transfer | When reassigned, the agent finishes the active ticket first and then spends 10 minutes switching without serving anyone. Committed transfers cannot be cancelled. Upon arrival the agent pulls the oldest waiting ticket. |
| Arrivals | Independent Poisson draws per 5-minute tick with synthetic base rates of 1.65 Urgent and 1.70 Routine per half-hour. Regular shifts include a 90-minute busy window at 2.45 and 2.20, while peak shifts run a 120-minute busy window at 3.30 and 2.65 with a random start time. |
| Loss weights | 3 per first Urgent SLA breach, 1 per first Routine breach, 0.03 per waiting-ticket tick, 0.10 per transfer tick, and 0.75 per ticket open at closing. Q-learning receives negative loss as reward. |

Backlog at closing counts every open ticket, including tickets currently in service. Only tickets whose SLA deadline falls at or before minute 480 enter the breach denominator, so an unserved ticket due before closing triggers both a breach and a backlog charge, whereas a late arrival due after minute 480 counts only toward backlog. Mean wait measures minutes from arrival to service start and is censored at closing for tickets still waiting.

## Tabular observation and actions

Each queue's waiting count is binned into four buckets: 0, 1 to 2, 3 to 5, and 6 or more. Oldest waiting ticket age is binned against that queue's SLA:

| Queue | Empty | Under half SLA | Half to below SLA | At or past SLA |
| --- | --- | --- | --- | --- |
| Urgent | Separate bin | 0 to 29 min | 30 to 59 min | 60+ min |
| Routine | Separate bin | 0 to 59 min | 60 to 119 min | 120+ min |

Alongside those four queue features, the state includes the flexible agent's current queue, their status (idle, busy, committed to transfer, or switching), and the 2-hour block of the shift. Two actions exist: target Urgent or target Routine. Committed transfers ignore new actions. Because the table compresses exact queue details and drops remaining service time, distinct shift configurations share the same state key.

## Training and evaluation split

1. Sample independent regular shifts for training, fixed regular and peak shifts for validation, and fresh regular and peak shifts for testing. Never tune on test.
2. Train five Q-learning agents for 6,000 regular shifts each using learning rate 0.12, discount factor 1.0 (finite shift horizon), and exponential epsilon-greedy decay from 1.0 down to 0.05 with greedy ties broken in favor of the current queue. Freeze all five policies, pick the best one by mean validation cost across the equal-sized regular and peak validation sets, and report all five seeds on test.
3. Sweep baseline Urgent queue-length thresholds from 0 (always Urgent) to 12 on the exact same validation objective, breaking exact ties toward the lower threshold. Both use identical transfer rules.
4. Test the two frozen policies on 500 regular shifts and 500 peak shifts with paired arrivals and paired per-ticket service times. Compute a 95% paired bootstrap interval over test shifts for the cost difference, and break out breach counts, breach rates, mean wait, closing backlog, transfers, and total cost separately by queue.
5. Run a separate 80-shift peak pilot before training using fixed allocations and a simple cutoff of 3 to verify that peak demand creates a real capacity trade-off without touching validation or test seeds.
