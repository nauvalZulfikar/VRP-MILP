"""Single-page Streamlit dashboard for VRPOD MILP.

Sidebar: instance parameters.
Main: interactive solve + comparison of baseline vs with-crowd-shippers,
route plots, detour heatmap, savings metrics.

Run with:
    streamlit run src/dashboard.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import io

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.instances import Instance, CrowdShipper, detour_for, toy_instance, euclidean
from src.vrp_milp import solve
from src.visualize import plot_solution, plot_comparison

st.set_page_config(
    page_title="VRPOD MILP — Crowd-Shipping Optimisation",
    page_icon="📐",
    layout="wide",
)


def sidebar_controls() -> dict:
    st.sidebar.title("📐 VRPOD MILP")
    st.sidebar.caption("Aston PhD application prototype — p196342")

    st.sidebar.markdown("### Instance parameters")
    n_customers = st.sidebar.slider("Number of customers", 4, 16, 8, 1)
    n_trucks = st.sidebar.slider("Number of trucks", 1, 5, 2, 1)
    truck_capacity = st.sidebar.slider("Truck capacity (parcels)", 2, 12, 5, 1)
    n_cs = st.sidebar.slider("Crowd-shippers available", 0, 8, 3, 1)
    seed = st.sidebar.number_input("Random seed", 1, 9999, 42)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### Jump to section")
    st.sidebar.markdown(
        """
- [📍 Instance Overview](#instance-overview)
- [⚖️ Solve & Compare](#solve-and-compare)
- [🌡️ Detour Heatmap](#detour-heatmap)
- [ℹ️ About](#about)
"""
    )
    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Companion repos:\n"
        "- [Mini Digital Twin](https://github.com/nauvalZulfikar/Mini-Digital-Twin)\n"
        "- [LLM Shipper Profiles](https://github.com/nauvalZulfikar/LLM-Shipper-Profiles-)\n"
        "- [Crowd-Shipping ABM](https://github.com/nauvalZulfikar/Crowd-Shipping-ABM-)"
    )
    return {
        "n_customers": n_customers,
        "n_trucks": n_trucks,
        "truck_capacity": truck_capacity,
        "n_cs": n_cs,
        "seed": seed,
    }


def build_instance(p: dict) -> Instance:
    import random

    rng = random.Random(p["seed"])
    depot = (5.0, 5.0)
    customers = [(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(p["n_customers"])]
    demands = [1] * p["n_customers"]
    cs = [
        CrowdShipper(
            id=m,
            origin=(rng.uniform(0, 10), rng.uniform(0, 10)),
            destination=(rng.uniform(0, 10), rng.uniform(0, 10)),
            detour_budget_km=rng.uniform(2.0, 4.0),
            rate_per_km=rng.uniform(0.6, 1.2),
        )
        for m in range(p["n_cs"])
    ]
    return Instance(
        depot=depot,
        customers=customers,
        demands=demands,
        n_trucks=p["n_trucks"],
        truck_capacity=p["truck_capacity"],
        truck_cost_per_km=1.0,
        crowd_shippers=cs,
        name=f"streamlit-{p['n_customers']}c-{p['n_trucks']}t-{p['n_cs']}cs",
    )


def section_header() -> None:
    st.title("📐 VRPOD MILP — Vehicle Routing with Occasional Drivers")
    st.markdown(
        "**Mixed-Integer Linear Programming** formulation of the Vehicle Routing Problem "
        "with Occasional Drivers (Archetti, Savelsbergh & Speranza, 2016), "
        "solved with `scipy.optimize.milp` (HiGHS branch-and-bound)."
    )
    st.caption(
        "Built for **Aston PhD application p196342** · Supervisors Dr. Sajadi & Dr. Al-Bazi · "
        "Aston Business School (Operations & SCM)"
    )
    st.divider()


def section_instance_overview(inst: Instance) -> None:
    st.header("📍 Instance Overview", anchor="instance-overview")
    cols = st.columns(4)
    cols[0].metric("Customers", inst.n_customers())
    cols[1].metric("Trucks", inst.n_trucks)
    cols[2].metric("Truck capacity", inst.truck_capacity)
    cols[3].metric("Crowd-shippers", len(inst.crowd_shippers))

    fig, ax = plt.subplots(figsize=(7, 7))
    ax.scatter(*inst.depot, color="black", s=200, marker="s", label="Depot", zorder=5)
    for i, c in enumerate(inst.customers):
        ax.scatter(*c, color="#1F3864", s=80, zorder=4)
        ax.annotate(f"C{i}", xy=c, xytext=(4, 4), textcoords="offset points", fontsize=9)
    for m, s in enumerate(inst.crowd_shippers):
        ax.scatter(*s.origin, color="#9467bd", marker="^", s=80, zorder=3)
        ax.scatter(*s.destination, color="#9467bd", marker="v", s=80, zorder=3)
        ax.plot(
            [s.origin[0], s.destination[0]],
            [s.origin[1], s.destination[1]],
            color="#9467bd",
            linestyle=":",
            alpha=0.4,
            linewidth=1,
        )
        ax.annotate(f"S{m}", xy=s.origin, xytext=(3, 3), textcoords="offset points", fontsize=8)
    ax.set_xlim(-1, 11)
    ax.set_ylim(-1, 11)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_title("Instance layout: depot (black), customers (blue), crowd-shipper routes (purple)")
    ax.legend(loc="upper right")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)
    st.divider()


def _figure_from_solution(inst: Instance, sol, title: str):
    out = Path(__file__).parent.parent / "tmp_plot.png"
    plot_solution(inst, sol, title, str(out))
    return out


def section_solve(inst: Instance) -> None:
    st.header("⚖️ Solve & Compare", anchor="solve-and-compare")
    st.caption(
        "Solve the MILP twice — once trucks-only (baseline), once with crowd-shippers — "
        "and compare total cost."
    )

    if st.button("▶ Solve MILP", type="primary", key="solve_btn"):
        with st.spinner("Solving baseline (trucks only)..."):
            sol_b = solve(inst, allow_crowdshippers=False)
        with st.spinner("Solving with crowd-shippers enabled..."):
            sol_cs = solve(inst, allow_crowdshippers=True)
        st.session_state.sol_b = sol_b
        st.session_state.sol_cs = sol_cs
        st.session_state.sol_inst = inst
        st.success("Solved.")

    if "sol_b" not in st.session_state:
        st.info("Click **▶ Solve MILP** to run baseline and with-crowd-shippers, then compare.")
        st.divider()
        return

    sol_b = st.session_state.sol_b
    sol_cs = st.session_state.sol_cs

    cols = st.columns(4)
    cols[0].metric("Baseline cost", f"{sol_b.objective:.2f}")
    cols[1].metric("With crowd-shippers", f"{sol_cs.objective:.2f}")
    if sol_b.objective > 0 and sol_cs.objective < float("inf"):
        savings = sol_b.objective - sol_cs.objective
        savings_pct = 100 * savings / sol_b.objective
        cols[2].metric("Cost reduction", f"{savings:.2f}", delta=f"-{savings_pct:.1f}%")
    cols[3].metric("Crowd-shippers used", f"{len(sol_cs.crowdshipper_assignments)}/{len(inst.crowd_shippers)}")

    st.markdown("#### Route plots (side-by-side)")
    out_path = Path(__file__).parent.parent / "figures" / "tmp_comparison.png"
    out_path.parent.mkdir(exist_ok=True)
    plot_comparison(inst, sol_b, sol_cs, str(out_path))
    st.image(str(out_path), use_container_width=True)

    st.markdown("#### Assignment detail")
    with st.expander("Baseline (trucks only)"):
        for k, route in enumerate(sol_b.truck_assignments):
            st.write(f"**Truck {k}:** customers {route}")
    with st.expander("With crowd-shippers"):
        for k, route in enumerate(sol_cs.truck_assignments):
            st.write(f"**Truck {k}:** customers {route}")
        st.write("**Crowd-shipper assignments:**")
        for m, c in sol_cs.crowdshipper_assignments.items():
            shipper = inst.crowd_shippers[m]
            cust = inst.customers[c]
            det = detour_for(shipper, cust)
            st.write(
                f"- Shipper {m} → Customer {c} (detour {det:.2f} km, budget {shipper.detour_budget_km:.2f} km)"
            )
    st.divider()


def section_detour_heatmap(inst: Instance) -> None:
    st.header("🌡️ Detour Heatmap", anchor="detour-heatmap")
    st.caption(
        "Detour (in km) for each crowd-shipper to deliver each customer. "
        "Greyed cells = exceed the shipper's personal detour budget (infeasible)."
    )
    N = inst.n_customers()
    M = len(inst.crowd_shippers)
    if M == 0:
        st.warning("No crowd-shippers in current instance. Increase the slider in the sidebar.")
        return

    mat = np.full((M, N), np.nan)
    for m, s in enumerate(inst.crowd_shippers):
        for c, cust in enumerate(inst.customers):
            d = detour_for(s, cust)
            if d <= s.detour_budget_km:
                mat[m, c] = d

    df = pd.DataFrame(
        mat,
        index=[f"S{m} (budget {inst.crowd_shippers[m].detour_budget_km:.1f}km)" for m in range(M)],
        columns=[f"C{c}" for c in range(N)],
    )
    fig = px.imshow(
        df.values,
        x=df.columns.tolist(),
        y=df.index.tolist(),
        color_continuous_scale="Viridis",
        text_auto=".2f",
        aspect="auto",
        labels={"color": "Detour (km)"},
    )
    fig.update_layout(height=320)
    st.plotly_chart(fig, use_container_width=True)
    st.divider()


def section_about() -> None:
    st.header("ℹ️ About", anchor="about")
    st.markdown(
        """
This prototype was built for **PhD application p196342** at Aston Business School
(Operations & Supply Chain Management Department, supervisors Dr. Sajadi & Dr. Al-Bazi).

### MILP Formulation
- Decision variables: `y[m,c]` (occasional driver `m` delivers customer `c`) and
  `z[k,c]` (truck `k` delivers customer `c`)
- Objective: minimise total truck cost + crowd-shipper compensation
- Constraints: every customer served once, truck capacity, crowd-shipper capacity (≤1 parcel),
  detour budget pre-processing
- Solver: `scipy.optimize.milp` (HiGHS branch-and-bound, bundled with SciPy ≥ 1.9)

### Phase B extension plan
The current formulation approximates truck routing cost as `2·d(depot,c)` per customer.
Future work will replace this with explicit MTZ subtour-elimination routing, scale to
20-50 customers, and benchmark against the Sampaio (2020) instance set.

### Citations
- **Archetti, Savelsbergh & Speranza (2016)** — VRPOD foundational paper
- **Sampaio et al. (2020)** — survey of crowdsourced freight delivery formulations
- **Cleophas et al. (2019)** — collaborative urban transportation framing

### Author
**Nauval Zulfikar** — MSc Business Analytics (Aston, 2024, 1:1 First Class).
MSc dissertation supervised by Dr. Ammar Al-Bazi.

[Portfolio](https://nauvalzulfikar.vercel.app) · [GitHub](https://github.com/nauvalZulfikar) · [LinkedIn](https://linkedin.com/in/nauval-zulfikar/)
"""
    )


def main() -> None:
    params = sidebar_controls()
    inst = build_instance(params)

    section_header()
    section_instance_overview(inst)
    section_solve(inst)
    section_detour_heatmap(inst)
    section_about()


if __name__ == "__main__":
    main()
