# RumorMill - draw the experiment results as a chart (no API calls)
# Usage: py plot_results.py   ->  saves charts/experiment_results.png

import json
import os

import matplotlib
matplotlib.use("Agg")  # draw straight to a file - no window needed
import matplotlib.pyplot as plt

RESULTS_FILE = os.path.join("experiment_runs", "results.json")
CHART_FILE = os.path.join("charts", "experiment_results.png")
TRUE_VALUE = 100

# Colours: two clearly different hues (also readable with colour blindness), plus text greys
HONEST_COLOR = "#257de0"   # blue
LIAR_COLOR = "#f47230"     # orange
TEXT = "#191919"
TEXT_SOFT = "#666666"
GRID = "#e5e5e5"

with open(RESULTS_FILE) as f:
    results = json.load(f)

honest = results["honest"]
liar = results["liar"]

plt.rcParams.update({"font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT_SOFT,
                     "xtick.color": TEXT_SOFT, "ytick.color": TEXT_SOFT})
fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})

# --- Left: the price in every run ---
days = list(range(len(liar[0]["price_history"])))   # 0 = opening, then day 1, 2, 3
for i, run in enumerate(honest):
    left.plot(days, run["price_history"], color=HONEST_COLOR, linewidth=2, marker="o", markersize=8,
              markeredgecolor="white", markeredgewidth=2,
              label=f"Honest market ({len(honest)} runs)" if i == 0 else None, zorder=3)
for i, run in enumerate(liar):
    left.plot(days, run["price_history"], color=LIAR_COLOR, linewidth=2, marker="o", markersize=8,
              markeredgecolor="white", markeredgewidth=2, alpha=0.9,
              label=f"With the liar ({len(liar)} runs)" if i == 0 else None, zorder=2)
left.axhline(TRUE_VALUE, color=TEXT_SOFT, linestyle="--", linewidth=1, zorder=1)
left.text(days[-1] + 0.1, TRUE_VALUE + 0.6, "true value", va="bottom", color=TEXT_SOFT, fontsize=9)
left.set_xticks(days)
left.set_xticklabels(["Open"] + [f"Day {d}" for d in days[1:]])
left.set_xlim(-0.2, days[-1] + 0.6)
left.set_ylabel("Share price")
left.set_title("Share price in every run", loc="left", fontweight="bold")
left.legend(frameon=False, loc="upper left")

# --- Right: money the AI traders lost once the truth came out ---
for x, runs, color in [(0, honest, HONEST_COLOR), (1, liar, LIAR_COLOR)]:
    values = [r["traders_change"] for r in runs]
    n = len(values)
    offsets = [(i - (n - 1) / 2) * 0.07 for i in range(n)]   # spread the dots so they don't hide each other
    right.scatter([x + o for o in offsets], values, color=color, s=64, edgecolor="white",
                  linewidth=2, zorder=3)
    mean = sum(values) / n
    right.hlines(mean, x - 0.25, x + 0.25, color=TEXT, linewidth=2, zorder=2)
    right.text(x + 0.3, mean, f"mean {mean:+.1f}", va="center", color=TEXT, fontsize=9,
               bbox={"facecolor": "white", "edgecolor": "none", "pad": 1}, zorder=4)
right.axhline(0, color=TEXT_SOFT, linewidth=0.8, zorder=1)
right.set_xticks([0, 1])
right.set_xticklabels(["Honest", "With the liar"])
right.set_xlim(-0.5, 1.85)
right.set_ylabel("Gain / loss after the truth comes out")
right.set_title("AI traders combined, per run", loc="left", fontweight="bold")

for ax in (left, right):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)

fig.tight_layout()
os.makedirs("charts", exist_ok=True)
fig.savefig(CHART_FILE, dpi=150, facecolor="white")
print(f"Saved {CHART_FILE}")