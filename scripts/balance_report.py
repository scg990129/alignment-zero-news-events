"""Run repeated reference simulations and report coverage and pacing."""
import argparse
import json
from collections import Counter
from simulate_events import Simulation
from validate_data import validate_project

def report(runs, seed, mvp=False):
    counts, options, totals, gaps, pending = Counter(), Counter(), [], [], 0
    expected = set()
    for i in range(runs):
        sim = Simulation(seed + i, mvp=mvp)
        expected.update(sim.events)
        result = sim.run()
        totals.append(len(result["events"]))
        months = [0] + [e["month"] for e in result["events"]] + [121]
        gaps.append(max(b - a - 1 for a, b in zip(months, months[1:])))
        for e in result["events"]:
            counts[e["event"]] += 1
            options[e["event"] + "/" + e["option"]] += 1
        pending += len(result["pending"])
    return {"runs": runs, "first_seed": seed, "mvp": mvp,
            "events_per_run": {"min": min(totals), "mean": round(sum(totals)/runs, 2), "max": max(totals)},
            "longest_empty_months": max(gaps), "pending_at_end": pending,
            "never_observed": sorted(expected - set(counts)),
            "event_counts": dict(sorted(counts.items())), "option_counts": dict(sorted(options.items()))}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=int, default=100)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--mvp", action="store_true")
    a = p.parse_args()
    if a.runs < 1: p.error("--runs must be positive")
    validate_project()
    print(json.dumps(report(a.runs, a.seed, a.mvp), ensure_ascii=False, indent=2))
