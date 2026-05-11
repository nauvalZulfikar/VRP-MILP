"""Run baseline (trucks only) and with-crowd-shippers, save plots + summary."""

from __future__ import annotations

import json
from pathlib import Path

from src.instances import toy_instance
from src.visualize import plot_comparison, plot_solution
from src.vrp_milp import solve

FIGURES = Path(__file__).parent.parent / "figures"


def main() -> None:
    inst = toy_instance(seed=42)
    print(f"Instance: {inst.name}")
    print(f"  Customers: {inst.n_customers()}  Trucks: {inst.n_trucks} (Q={inst.truck_capacity})  Crowd-shippers: {len(inst.crowd_shippers)}")

    print("\n[1/2] Solving baseline (trucks only)...")
    sol_baseline = solve(inst, allow_crowdshippers=False)
    print(f"  Status: {sol_baseline.status}")
    print(f"  Objective: {sol_baseline.objective:.2f}")
    print(f"  Truck assignments: {sol_baseline.truck_assignments}")

    print("\n[2/2] Solving with crowd-shippers enabled...")
    sol_cs = solve(inst, allow_crowdshippers=True)
    print(f"  Status: {sol_cs.status}")
    print(f"  Objective: {sol_cs.objective:.2f}")
    print(f"  Truck assignments: {sol_cs.truck_assignments}")
    print(f"  Crowd-shipper assignments: {sol_cs.crowdshipper_assignments}")

    if sol_baseline.objective > 0:
        savings = sol_baseline.objective - sol_cs.objective
        savings_pct = 100 * savings / sol_baseline.objective
        print(f"\n=== Savings from crowd-shipping: {savings:.2f} ({savings_pct:.1f}%) ===")

    FIGURES.mkdir(exist_ok=True)
    plot_solution(inst, sol_baseline, "Baseline — trucks only", FIGURES / "baseline.png")
    plot_solution(inst, sol_cs, "With crowd-shippers", FIGURES / "with_cs.png")
    plot_comparison(inst, sol_baseline, sol_cs, FIGURES / "comparison.png")
    print(f"\nFigures saved to {FIGURES}/")

    summary = {
        "instance": inst.name,
        "baseline": {
            "objective": sol_baseline.objective,
            "truck_assignments": sol_baseline.truck_assignments,
            "crowdshipper_assignments": sol_baseline.crowdshipper_assignments,
        },
        "with_crowdshippers": {
            "objective": sol_cs.objective,
            "truck_assignments": sol_cs.truck_assignments,
            "crowdshipper_assignments": sol_cs.crowdshipper_assignments,
        },
    }
    if sol_baseline.objective > 0:
        summary["savings"] = sol_baseline.objective - sol_cs.objective
        summary["savings_pct"] = 100 * summary["savings"] / sol_baseline.objective
    (FIGURES / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"Summary saved to {FIGURES / 'summary.json'}")


if __name__ == "__main__":
    main()
