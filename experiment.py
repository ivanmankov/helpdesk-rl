"""Train Q-learning, select both policies on validation, and evaluate on held-out shifts."""

import argparse
import hashlib
import json
import platform
import random
import statistics
from collections import defaultdict
from pathlib import Path

from helpdesk import Desk, QUEUES, ROUTINE, SHIFT, URGENT, generate_shift

TRAIN_SEEDS = (7, 19, 42, 55, 81)
EPISODES = 6000
ALPHA = 0.12
THRESHOLDS = range(13)
KINDS = ("regular", "peak")
SPLITS = {
    "pilot": (1001, 1002, 80),
    "validation": (2001, 2002, 250),
    "test": (3001, 3002, 500),
}


def make_split(name):
    regular_seed, peak_seed, count = SPLITS[name]
    result = {}
    for kind, seed in zip(KINDS, (regular_seed, peak_seed), strict=True):
        rng = random.Random(seed)
        result[kind] = [generate_shift(rng, kind) for _ in range(count)]
    return result


def greedy(values, home):
    alternate = 1 - home
    return alternate if values[alternate] > values[home] else home


def train(seed):
    demand_rng = random.Random(100_000 + seed)
    explore_rng = random.Random(200_000 + seed)
    q = defaultdict(lambda: [0.0, 0.0])
    for episode in range(EPISODES):
        desk = Desk(generate_shift(demand_rng, "regular"))
        epsilon = max(0.05, 0.998 ** episode)
        state = desk.state()
        while desk.clock < SHIFT:
            values = q[state]
            if explore_rng.random() < epsilon:
                action = explore_rng.choice(QUEUES)
            else:
                action = greedy(values, desk.home)
            reward = desk.step(action)
            next_state = desk.state()
            continuation = max(q[next_state]) if desk.clock < SHIFT else 0.0
            values[action] += ALPHA * (reward + continuation - values[action])
            state = next_state
    return dict(q)


def threshold_policy(threshold):
    return lambda desk: URGENT if len(desk.queues[URGENT]) >= threshold else ROUTINE


def learned_policy(q):
    return lambda desk: greedy(q.get(desk.state(), (0.0, 0.0)), desk.home)


def evaluate(policy, shifts):
    records = []
    for demands in shifts:
        desk = Desk(demands)
        while desk.clock < SHIFT:
            desk.step(policy(desk))
        records.append(desk.metrics())
    return records


def summarize(rows):
    result = {key: statistics.fmean(row[key] for row in rows)
              for key in rows[0]}
    for queue in ("urgent", "routine"):
        eligible = sum(row[f"{queue}_eligible"] for row in rows)
        arrived = sum(row[f"{queue}_arrived"] for row in rows)
        result[f"{queue}_breach_pct"] = 100 * sum(row[f"{queue}_breached"] for row in rows) / eligible
        result[f"{queue}_mean_wait"] = sum(row[f"{queue}_wait_minutes"] for row in rows) / arrived
    return result


def score(policy, split):
    return statistics.fmean(
        summarize(evaluate(policy, shifts))["cost"] for shifts in split.values()
    )


def bootstrap_cost(baseline, agent, seed):
    deltas = [b["cost"] - a["cost"] for b, a in zip(baseline, agent, strict=True)]
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(deltas, k=len(deltas))) for _ in range(2000))
    return {"saving": statistics.fmean(deltas), "lo": means[49], "hi": means[1949]}


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def pilot(out):
    split = make_split("pilot")
    policies = {
        "always_urgent": threshold_policy(0),
        "always_routine": lambda desk: ROUTINE,
        "threshold_3": threshold_policy(3),
    }
    results = {
        name: {kind: summarize(evaluate(policy, shifts)) for kind, shifts in split.items()}
        for name, policy in policies.items()
    }
    save_json(out / "pilot.json", results)
    for name, summaries in results.items():
        peak = summaries["peak"]
        print(name, "peak", f"cost {peak['cost']:.2f}",
              f"open urgent {peak['urgent_open']:.2f}, routine {peak['routine_open']:.2f}",
              flush=True)


def run(out):
    validation = make_split("validation")
    baseline_scores = {threshold: score(threshold_policy(threshold), validation)
                       for threshold in THRESHOLDS}
    best_threshold = min(baseline_scores, key=baseline_scores.get)
    print("Baseline validation threshold:", best_threshold, flush=True)

    policies = {}
    agent_scores = {}
    for seed in TRAIN_SEEDS:
        q = train(seed)
        policies[seed] = q
        agent_scores[seed] = score(learned_policy(q), validation)
        print(f"Training seed {seed}: {len(q)} states, validation cost {agent_scores[seed]:.3f}",
              flush=True)
    best_seed = min(agent_scores, key=agent_scores.get)
    save_json(out / "selected_q.json", [
        [list(state), values] for state, values in sorted(policies[best_seed].items())
    ])
    test = make_split("test")
    test_results = {}
    summaries = {}
    sensitivity = {}
    savings = {}
    for i, (kind, shifts) in enumerate(test.items()):
        baseline = evaluate(threshold_policy(best_threshold), shifts)
        agent = evaluate(learned_policy(policies[best_seed]), shifts)
        test_results[kind] = {"baseline": baseline, "q_learning": agent}
        summaries[kind] = {method: summarize(rows) for method, rows in test_results[kind].items()}
        savings[kind] = bootstrap_cost(baseline, agent, 9000 + i)
        sensitivity[kind] = {
            seed: summarize(agent if seed == best_seed else evaluate(learned_policy(q), shifts))
            for seed, q in policies.items()
        }
    for kind, pairs in test_results.items():
        for baseline, agent in zip(pairs["baseline"], pairs["q_learning"], strict=True):
            for queue in ("urgent", "routine"):
                for metric in ("arrived", "eligible"):
                    assert baseline[f"{queue}_{metric}"] == agent[f"{queue}_{metric}"]
    save_json(out / "test_shifts.json", test_results)
    save_json(out / "results.json", {
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "source_sha256": {name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                          for name in ("helpdesk.py", "experiment.py", "protocol.md")},
        "splits": SPLITS,
        "training_seeds": TRAIN_SEEDS,
        "training_shifts_per_seed": EPISODES,
        "threshold_validation": baseline_scores,
        "agent_validation": agent_scores,
        "selected_threshold": best_threshold,
        "selected_seed": best_seed,
        "test": summaries,
        "cost_savings": savings,
        "seed_sensitivity": sensitivity,
    })
    for kind, result in summaries.items():
        print(kind, {method: round(metrics["cost"], 3) for method, metrics in result.items()},
              savings[kind], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.pilot:
        pilot(args.output)
    else:
        run(args.output)


if __name__ == "__main__":
    main()
