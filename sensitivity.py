"""Evaluate frozen policies while varying the intensity of Urgent arrivals."""

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path

from experiment import bootstrap_cost, evaluate, learned_policy, save_json, summarize, threshold_policy
from helpdesk import DECISION, MAX_SERVICE, MIN_SERVICE, URGENT, Demand, generate_shift, poisson

LEVELS = (0.0, 0.6, 1.2, 1.8)
SHIFT_COUNT = 500
BASE_SEED, SURGE_SEED = 4101, 4102
SURGE_START, SURGE_END = 36, 60


def shifts_by_level():
    base_rng = random.Random(BASE_SEED)
    surge_rng = random.Random(SURGE_SEED)
    groups = {level: [] for level in LEVELS}
    for _ in range(SHIFT_COUNT):
        base = generate_shift(base_rng, "regular")
        surge = []
        for tick in range(SURGE_START, SURGE_END):
            for _ in range(poisson(surge_rng, LEVELS[-1] / DECISION)):
                service = surge_rng.randint(MIN_SERVICE[URGENT], MAX_SERVICE[URGENT])
                surge.append((surge_rng.random(), Demand(URGENT, tick, service)))
        previous = Counter()
        for level in LEVELS:
            added = [ticket for mark, ticket in surge if mark < level / LEVELS[-1]]
            total = Counter(added)
            assert not previous - total
            groups[level].append(base + tuple(added))
            previous = total
    return groups


def run(source, output):
    main = json.loads((source / "results.json").read_text())
    q_file = source / "selected_q.json"
    checkpoint = q_file.read_bytes()
    q = {tuple(state): values for state, values in json.loads(checkpoint)}
    baseline = threshold_policy(main["selected_threshold"])
    agent = learned_policy(q)
    results = {}
    for i, (level, shifts) in enumerate(shifts_by_level().items()):
        pairs = evaluate(baseline, shifts), evaluate(agent, shifts)
        results[str(level)] = {
            "threshold": summarize(pairs[0]),
            "q_learning": summarize(pairs[1]),
            "cost_savings": bootstrap_cost(*pairs, seed=9400 + i),
        }
    save_json(output, {
        "base_seed": BASE_SEED,
        "surge_seed": SURGE_SEED,
        "shifts_per_level": SHIFT_COUNT,
        "threshold": main["selected_threshold"],
        "training_seed": main["selected_seed"],
        "q_sha256": hashlib.sha256(checkpoint).hexdigest(),
        "extra_urgent_per_half_hour": results,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    run(args.results_dir, args.results_dir / "sensitivity.json")
