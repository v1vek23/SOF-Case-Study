"""Plot the paired Sharpe ratios, reallocation charges, and realized risk."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


COLORS = {"micro": "#007C83", "large": "#8A4500"}


def plot(results, directory):
    directory.mkdir(parents=True, exist_ok=True)
    horizons = results["horizons"]
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 230})
    fig, (left, right) = plt.subplots(1, 2, figsize=(8.3, 3.8), layout="constrained")
    for i, (length, result) in enumerate(horizons.items()):
        for shift, size in ((-.13, "micro"), (.13, "large")):
            left.scatter(result[size], i + shift, color=COLORS[size], s=53,
                         label=size.title() if i == 0 else None)
        lower, upper = result["bootstrap"][0]["interval_95"]
        right.hlines(i, lower, upper, color="#384657", linewidth=2)
        right.scatter(result["difference"], i, color="#1D2939", s=38, zorder=3)
    for ax in (left, right):
        ax.set_yticks([0, 1], ["120 / 36", "60 / 36"])
        ax.set_ylim(1.44, -.44)
        ax.grid(axis="x", alpha=.22)
    left.legend(loc="best", frameon=False, fontsize=9, ncol=2)
    left.set_title("Mean 36-month cohort Sharpe", loc="left", fontsize=12)
    left.set_ylabel("IS / OOS months")
    right.axvline(0, color="#777777", linewidth=1, linestyle="--")
    right.set_title("Micro minus large", loc="left", fontsize=12)
    right.set_xlabel("Sharpe difference · 95% paired block interval", fontsize=9)
    fig.savefig(directory / "microcap_paired_sharpe.png", bbox_inches="tight", pad_inches=.12)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(8.3, 3.5), layout="constrained")
    for ax, (length, result) in zip(axes, horizons.items()):
        for size, data in result["calendar"].items():
            scenario = data["idle_cash_sensitivity"] or data["metrics_by_cost_bps"]
            ax.plot([int(x) for x in scenario], [m["sharpe"] for m in scenario.values()],
                    marker="o", color=COLORS[size], label=size.title(), linewidth=1.8)
        ax.axhline(0, color="#777777", linewidth=.8)
        suffix = " · idle-cash sensitivity" if result["calendar"]["micro"]["idle_months"] else ""
        ax.set_title(f"{length} / 36 months{suffix}", loc="left", fontsize=12)
        ax.set_xticks([0, 10, 25, 50])
        ax.grid(axis="y", alpha=.22)
        ax.set_xlabel("Factor-reallocation charge (bp per unit changed)")
    axes[0].set_ylabel("Cost-adjusted calendar Sharpe")
    axes[0].legend(frameon=False, fontsize=9)
    fig.savefig(directory / "microcap_cost_sensitivity.png", bbox_inches="tight", pad_inches=.12)
    plt.close(fig)

    fig, (left, right) = plt.subplots(1, 2, figsize=(8.3, 3.8), layout="constrained")
    for i, (length, result) in enumerate(horizons.items()):
        for shift, size in ((-.13, "micro"), (.13, "large")):
            segment = result["segments"][size]
            left.scatter(segment["mean_oos_is_vol_ratio"], i + shift, color=COLORS[size],
                         marker="o", label=size.title() if i == 0 else None)
            left.scatter(segment["median_oos_is_vol_ratio"], i + shift, facecolors="white",
                         edgecolors=COLORS[size], marker="o")
            calendar = result["calendar"][size]
            scenario = calendar["idle_cash_sensitivity"] or calendar["metrics_by_cost_bps"]
            right.scatter(100 * scenario["0"]["monthly_vol"], i + shift, color=COLORS[size])
    for ax in (left, right):
        ax.set_yticks([0, 1], ["120 / 36", "60 / 36"])
        ax.set_ylim(1.44, -.44)
        ax.axvline(1, color="#777777", linestyle="--", linewidth=1)
        ax.grid(axis="x", alpha=.22)
    left.set_title("Cohort OOS / IS volatility", loc="left", fontsize=12)
    left.set_xlabel("Filled = mean  ·  open = median", fontsize=9)
    left.legend(loc="best", frameon=False, fontsize=9)
    right.set_title("Calendar monthly volatility", loc="left", fontsize=12)
    right.set_xlabel("Percent  ·  60 / 36 uses idle cash", fontsize=9)
    fig.savefig(directory / "microcap_realized_risk.png", bbox_inches="tight", pad_inches=.12)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path("data/extension-audit-fixes/results.json"))
    parser.add_argument("--figure-dir", type=Path, default=Path("outputs/figures/microcap-extension"))
    args = parser.parse_args()
    plot(json.loads(args.results.read_text()), args.figure_dir)
