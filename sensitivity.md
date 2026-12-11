# Urgent-demand stress test

After finishing the main comparison, I added a single-factor check that moves only the rate of extra Urgent arrivals while holding every other simulator setting constant. It draws 500 brand-new regular base shifts and injects extra Urgent tickets between minute 180 and minute 300 at four expected rates: 0, 0.6, 1.2, and 1.8 tickets per half-hour.

All four rates come from thinning one master Poisson stream. Nothing else moves. Every higher intensity keeps every single ticket from the lower levels with the exact same arrival timestamps and service times, while Routine traffic, staffing, SLA limits, and starting state stay fixed. Both frozen policies from the main run (threshold 1 and Q-learning seed 7) load straight from disk without retraining and see identical ticket streams at every level.

The comparison tracks average cost per shift, SLA breach rates by queue, and closing backlog by queue. Paired 95% bootstrap intervals test the policy gap inside each arrival level. Any trend across the four levels is descriptive.
