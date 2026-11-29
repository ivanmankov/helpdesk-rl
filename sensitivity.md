# Controlled stress test

This exploratory follow-up varies only the intensity of extra Urgent arrivals. It uses 500 new base shifts drawn from the regular scenario and independent random streams for the extra arrivals. On each shift, additional tickets arrive from minute 180 through minute 300. The four levels add an expected 0, 0.6, 1.2, or 1.8 Urgent arrivals per 30 minutes during that window.

Each higher level retains every ticket from the lower levels, including the existing arrival times and service requirements. Thinning one Poisson stream supplies the lower intensities. The Routine stream, staffing, starting state, service-time law, and SLA remain fixed. Both policies share the same tickets at each level. The threshold and Q-table were selected in the main experiment and are loaded unchanged. This follow-up was designed after the main experiment, and its results are reported separately.

Use average cost per shift and SLA breach rates by queue as the main comparison. Provide closing backlog separately for Urgent and Routine. For each level, the paired interval compares the two policies on the same shifts. A difference across levels is descriptive.
