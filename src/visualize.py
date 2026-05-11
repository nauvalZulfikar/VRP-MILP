"""Route visualisation for VRPOD solutions."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from src.instances import Instance
from src.vrp_milp import Solution

TRUCK_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]


def plot_solution(
    instance: Instance,
    solution: Solution,
    title: str,
    output_path: str | Path,
) -> None:
    fig, ax = plt.subplots(figsize=(8, 8))

    ax.scatter(*instance.depot, color="black", s=200, marker="s", zorder=5, label="Depot")
    for i, c in enumerate(instance.customers):
        ax.scatter(*c, color="#555555", s=80, zorder=4)
        ax.annotate(
            f"C{i}\n(d={instance.demands[i]})",
            xy=c,
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8,
        )

    for k, route in enumerate(solution.truck_assignments):
        color = TRUCK_COLORS[k % len(TRUCK_COLORS)]
        for c_idx in route:
            cust = instance.customers[c_idx]
            ax.plot(
                [instance.depot[0], cust[0]],
                [instance.depot[1], cust[1]],
                color=color,
                linewidth=1.6,
                alpha=0.7,
                label=f"Truck {k}" if c_idx == route[0] else None,
            )

    for m_idx, c_idx in solution.crowdshipper_assignments.items():
        shipper = instance.crowd_shippers[m_idx]
        cust = instance.customers[c_idx]
        ax.scatter(*shipper.origin, color="#9467bd", marker="^", s=80, zorder=3)
        ax.scatter(*shipper.destination, color="#9467bd", marker="v", s=80, zorder=3)
        ax.annotate(f"S{m_idx}.o", xy=shipper.origin, xytext=(3, 3), textcoords="offset points", fontsize=7)
        ax.annotate(f"S{m_idx}.d", xy=shipper.destination, xytext=(3, 3), textcoords="offset points", fontsize=7)
        ax.plot(
            [shipper.origin[0], cust[0], shipper.destination[0]],
            [shipper.origin[1], cust[1], shipper.destination[1]],
            color="#9467bd",
            linestyle="--",
            linewidth=1.4,
            alpha=0.7,
            label=f"Crowd-shipper {m_idx}" if m_idx == min(solution.crowdshipper_assignments) else None,
        )

    ax.set_xlim(-1, 11)
    ax.set_ylim(-1, 11)
    ax.set_xlabel("x (km)")
    ax.set_ylabel("y (km)")
    ax.set_title(f"{title}\nObjective: {solution.objective:.2f} | Status: {solution.status}")
    ax.legend(loc="upper right", fontsize=8)
    ax.grid(alpha=0.3)
    ax.set_aspect("equal")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)


def plot_comparison(
    instance: Instance,
    sol_baseline: Solution,
    sol_with_cs: Solution,
    output_path: str | Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(15, 7))
    for ax, sol, title in (
        (axes[0], sol_baseline, "Baseline (trucks only)"),
        (axes[1], sol_with_cs, "With crowd-shippers"),
    ):
        ax.scatter(*instance.depot, color="black", s=200, marker="s", zorder=5)
        for i, c in enumerate(instance.customers):
            ax.scatter(*c, color="#555555", s=70, zorder=4)
            ax.annotate(f"C{i}", xy=c, xytext=(4, 4), textcoords="offset points", fontsize=8)
        for k, route in enumerate(sol.truck_assignments):
            color = TRUCK_COLORS[k % len(TRUCK_COLORS)]
            for c_idx in route:
                cust = instance.customers[c_idx]
                ax.plot([instance.depot[0], cust[0]], [instance.depot[1], cust[1]], color=color, linewidth=1.6, alpha=0.7)
        for m_idx, c_idx in sol.crowdshipper_assignments.items():
            shipper = instance.crowd_shippers[m_idx]
            cust = instance.customers[c_idx]
            ax.plot(
                [shipper.origin[0], cust[0], shipper.destination[0]],
                [shipper.origin[1], cust[1], shipper.destination[1]],
                color="#9467bd",
                linestyle="--",
                linewidth=1.4,
                alpha=0.7,
            )
            ax.scatter(*shipper.origin, color="#9467bd", marker="^", s=70, zorder=3)
            ax.scatter(*shipper.destination, color="#9467bd", marker="v", s=70, zorder=3)
        ax.set_title(f"{title}\nCost: {sol.objective:.2f}")
        ax.grid(alpha=0.3)
        ax.set_aspect("equal")
        ax.set_xlim(-1, 11)
        ax.set_ylim(-1, 11)

    savings_pct = 100 * (sol_baseline.objective - sol_with_cs.objective) / sol_baseline.objective
    fig.suptitle(f"VRPOD Comparison — Crowd-shippers reduce cost by {savings_pct:.1f}%", fontsize=14)
    plt.tight_layout()
    plt.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
