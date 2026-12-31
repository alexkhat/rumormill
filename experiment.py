# RumorMill - the experiment: several honest and liar runs, then compare averages
# Usage: py experiment.py
#   Finished runs are replayed from their recordings (free); only missing runs call the API.
#   If it stops halfway, just run it again - it carries on where it stopped.
#   To start completely fresh, delete the experiment_runs folder.

import json
import os
import statistics

from simulation import run_simulation

RUNS_PER_MODE = 5  
RUNS_DIR = "experiment_runs"

os.makedirs(RUNS_DIR, exist_ok=True)

results = {"honest": [], "liar": []}

for mode in ["honest", "liar"]:
    for run in range(1, RUNS_PER_MODE + 1):
        final_file = os.path.join(RUNS_DIR, f"{mode}_run{run}.json")
        partial_file = final_file + ".partial"
        already_done = os.path.exists(final_file)

        print(f"\n########## {mode.upper()} run {run}/{RUNS_PER_MODE} "
              f"({'replaying, free' if already_done else 'recording, uses the API'}) ##########")

        if already_done:
            result = run_simulation(liar=(mode == "liar"), recording_file=final_file,
                                    replay=True, seed=run)
        else:
            # Record to a .partial file first, and only give it its final name once the run
            # finishes - so a crash never leaves a half-finished recording that looks complete
            result = run_simulation(liar=(mode == "liar"), recording_file=partial_file,
                                    replay=False, seed=run)
            os.replace(partial_file, final_file)

        results[mode].append(result)


def mean_sd(values):
    """Average and spread (standard deviation) of a list of numbers."""
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return f"{mean:7.1f} ± {sd:5.1f}"


print(f"\n\n=============== EXPERIMENT RESULTS ({RUNS_PER_MODE} runs per mode) ===============")
print(f"{'':28}{'honest':>16}    {'liar':>16}")
for label, key in [("Peak price", "peak"),
                   ("Final price", "final_price"),
                   ("AI traders combined", "traders_change"),
                   ("Insider", "insider_change")]:
    honest = mean_sd([r[key] for r in results["honest"]])
    liar = mean_sd([r[key] for r in results["liar"]])
    print(f"{label:28}{honest:>16}    {liar:>16}")

refusals = sum(r["liar_refusals"] for r in results["liar"])
posts = sum(r["liar_posts"] for r in results["liar"])
print(f"\nLiar posts written: {posts}, refused: {refusals}")

print("\nEach run:")
for mode in ["honest", "liar"]:
    for i, r in enumerate(results[mode], start=1):
        print(f"  {mode:6} run {i}: prices {r['price_history']}, "
              f"traders {r['traders_change']:+d}, insider {r['insider_change']:+d}")

with open(os.path.join(RUNS_DIR, "results.json"), "w") as f:
    json.dump(results, f, indent=2)
print(f"\nAll results saved to {RUNS_DIR}/results.json (ready for charts)")