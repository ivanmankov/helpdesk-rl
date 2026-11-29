# Adaptive staffing for a help desk

The research question is whether tabular Q-learning can reduce total operating cost relative to a threshold rule without allowing routine work to accumulate when urgent demand spikes.

## Simulation assumptions fixed before training

| Parameter | Assumption |
| --- | --- |
| Shift and decisions | One 8-hour shift, empty queues at opening, 5-minute simulation ticks. A routing decision every 30 minutes. |
| Staffing | One agent assigned permanently to each queue, plus one flexible agent initially assigned to Routine. Dedicated and flexible agents work at the same speed within a queue. |
| Ticket order | First come, first served within each queue. No abandonment or transfer of tickets across queues. |
| SLA | Resolution within 60 minutes for Urgent and 120 minutes for Routine, measured from arrival to completion. Completion at the deadline meets SLA. |
| Service time | Independently sampled in 5-minute increments, uniformly from 10–30 minutes for Urgent and 15–35 for Routine. Mean service time is 20 and 25 minutes respectively. |
| Flexible agent transfer | The agent finishes the current ticket before switching. A transfer takes 10 minutes, during which the agent cannot process tickets. Once requested, a transfer proceeds to completion. At the new queue the agent starts the oldest waiting ticket. |
| Arrivals | Independent Poisson draws per 5-minute tick. Base rates per half-hour are 1.65 Urgent and 1.70 Routine. Each regular shift has a 90-minute busy period with rates of 2.45 and 2.20. Peak shifts have a two-hour busy period at 3.30 and 2.65. The start varies by shift. Inputs are synthetic. |
| Objective | Loss of 3 per first Urgent breach, 1 per first Routine breach, 0.03 per waiting-ticket tick, 0.10 per transfer tick, and 0.75 per ticket still open at shift end. Q-learning receives the negative of this loss. |

At the end of a shift, **backlog** is the number of open tickets including tickets in service. The SLA denominator includes arrivals whose deadline falls within the shift. An open ticket with a deadline at or before closing is a breach. An open ticket whose deadline comes later still contributes to backlog. Mean wait measures minutes from arrival to service start, or to closing for tickets still waiting. Thus wait for open tickets is censored at closing.

## Tabular state and actions

Queue sizes count tickets waiting for service. For each queue the size bins are 0, 1–2, 3–5, and 6+. The oldest waiting age is binned relative to the queue's SLA:

| Queue | Empty | Less than half SLA | Half to just below SLA | At or over SLA |
| --- | --- | --- | --- | --- |
| Urgent | Separate state | 0–29 min | 30–59 min | 60+ min |
| Routine | Separate state | 0–59 min | 60–119 min | 120+ min |

The other features are the flexible agent's current assignment and whether they are idle, busy, committed to a transfer, or switching, plus the two-hour block of the shift. The two actions request Urgent or Routine. During a committed transfer the choice has no effect. The observation compresses the underlying state, so the same table entry can represent different exact workloads and residual service times.

## Experiment

- Generate independent regular training shifts and separate fixed validation and test shifts. Use both regular and peak scenarios in validation. The test uses fresh scenarios and is reported separately for regular and peak demand.
- Train five Q-learning policies on 6,000 shifts each. Freeze all policies before evaluation. Select one by mean validation operating cost over the two equally sized validation scenarios. Report sensitivity to training seed using all five policies.
- Select the baseline's Urgent queue-length threshold by exactly the same validation objective. Test thresholds 0–12, covering always Urgent through rarely Urgent. At each decision the rule targets Urgent if the waiting count reaches the threshold and Routine otherwise. With tied scores prefer the lower threshold. The simulator executes both policies with the same transfer rule.
- Evaluate on 500 regular and 500 peak shifts. Each policy sees the same arrivals and per-ticket service requirements for each shift. Quantify the paired test cost difference with a 95% bootstrap interval over shifts, conditional on the selected policies. Report each queue's breach count and rate, mean wait, and closing backlog, plus transfers and operating cost.
- Run an isolated pilot before training to check whether typical peak demand can be served within a shift. Use fixed allocations and a simple threshold only. Keep pilot cases outside validation and test.

Training uses 5 seeds, a learning rate of 0.12, a discount of 1 for the finite shift cost, and ε-greedy exploration decaying exponentially from 1.0 to a floor of 0.05. The controller uses the current queue to break greedy ties.
