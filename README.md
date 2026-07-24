# VRP-MILP — Vehicle Routing with Occasional Drivers (Crowd-Shippers)

> Mixed-Integer Linear Programming formulation of the **Vehicle Routing Problem
> with Occasional Drivers (VRPOD)** following Archetti, Savelsbergh, & Speranza (2016).
>
> Built for **Aston PhD application p196342** at Aston Business School.

---

## Problem definition

A fleet of conventional trucks must deliver parcels to a set of customers from a single
depot. In addition, a pool of **occasional drivers** (crowd-shippers) is available — each
travelling between a personal origin and destination, willing to accept *at most one parcel*
provided the resulting detour stays within their personal tolerance and the compensation
exceeds their reservation wage.

The planner solves a joint **assign-and-route** problem: which parcels are delivered by
trucks and which by crowd-shippers, so as to minimise total operational cost.

---

## Mathematical formulation

### Sets

| Symbol | Meaning |
|---|---|
| $C = \{1, \ldots, N\}$ | Customers requiring delivery |
| $K = \{1, \ldots, K\}$ | Conventional trucks (depot at node 0, capacity $Q$) |
| $M = \{1, \ldots, M\}$ | Occasional drivers (crowd-shippers) |

### Parameters

| Symbol | Meaning |
|---|---|
| $q_c$ | Parcel demand at customer $c$ |
| $d_{ij}$ | Euclidean distance between nodes $i$ and $j$ |
| $\delta_{mc} = d_{o_m, c} + d_{c, d_m} - d_{o_m, d_m}$ | Detour for shipper $m$ to deliver customer $c$ |
| $D_m$ | Maximum acceptable detour for shipper $m$ |
| $w_m$ | Per-kilometre compensation for shipper $m$ |
| $\tau$ | Truck operating cost per kilometre |

### Decision variables

$$
y_{mc} \in \{0, 1\}, \qquad z_{kc} \in \{0, 1\}
$$

- $y_{mc} = 1$ iff occasional driver $m$ delivers customer $c$
- $z_{kc} = 1$ iff truck $k$ delivers customer $c$

### Objective

Minimise total operational cost:

$$
\min \; \tau \sum_{k \in K} \sum_{c \in C} 2 \, d_{0c} \, z_{kc} \;+\; \sum_{m \in M} \sum_{c \in C} w_m \, \delta_{mc} \, y_{mc}
$$

The first term approximates each truck-served customer as a round-trip from the depot
(an upper bound on routed cost). The second term is the realised crowd-shipper compensation,
proportional to actual detour.

### Constraints

**Demand satisfaction.** Each customer is served exactly once, by either a truck or a crowd-shipper:

$$
\sum_{k \in K} z_{kc} + \sum_{m \in M} y_{mc} = 1, \qquad \forall c \in C
$$

**Truck capacity.** Each truck cannot exceed its capacity:

$$
\sum_{c \in C} q_c \, z_{kc} \le Q, \qquad \forall k \in K
$$

**Crowd-shipper capacity.** Each occasional driver carries at most one parcel:

$$
\sum_{c \in C} y_{mc} \le 1, \qquad \forall m \in M
$$

**Detour feasibility.** Pre-process: $y_{mc} = 0$ whenever $\delta_{mc} > D_m$.

---

## Solver

The model is solved with **`scipy.optimize.milp`** (HiGHS branch-and-bound, bundled with
SciPy ≥ 1.9). The formulation translates cleanly to **Pyomo**, **Gurobi**, **CPLEX**, or
**Google OR-Tools** for production deployment.

---

## Results

We run two scenarios on an 8-customer Birmingham-inspired toy instance with $K=2$ trucks
($Q=4$ each) and $M=3$ crowd-shippers:

| Scenario | Total cost | Customers via crowd-shippers | Cost reduction |
|---|---|---|---|
| Baseline (trucks only) | **63.84** | 0 | — |
| With crowd-shippers | **39.29** | 3 | **−38.5%** |

Numbers above are the committed run on the `toy-8c-2t-3cs` instance
([`figures/summary.json`](figures/summary.json)); route plots and this table are regenerated
by `python -m src.run_comparison`.

---

## Files

```
src/
├── instances.py        # Toy instance generator (Birmingham-inspired layout)
├── vrp_milp.py         # scipy.optimize.milp formulation + solver wrapper
├── visualize.py        # matplotlib + networkx route plots
└── run_comparison.py   # Run baseline vs with-crowd-shipper scenarios, save figures
notebooks/
└── demo.ipynb          # Walkthrough notebook
figures/
└── (generated route plots: baseline.png, with_cs.png, comparison.png)
```

---

## Quick start

**Prerequisites:** Python 3.9+ · solver is bundled (HiGHS ships inside SciPy — no Gurobi/CPLEX licence needed).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Run baseline vs with crowd-shippers, save figures
python -m src.run_comparison

# Or explore interactively
jupyter notebook notebooks/demo.ipynb
```

**Expected output:**

```
Instance: toy-8c-2t-3cs
  Customers: 8  Trucks: 2 (Q=4)  Crowd-shippers: 3

[1/2] Solving baseline (trucks only)...
  Status: Optimal
  Objective: 63.84
[2/2] Solving with crowd-shippers enabled...
  Status: Optimal
  Objective: 39.29
  Crowd-shipper assignments: {0: 0, 1: 3, 2: 2}

=== Savings from crowd-shipping: 24.56 (38.5%) ===
Figures saved to figures/
```

---

## Citations

- **Archetti, Savelsbergh, Speranza (2016)** — *The Vehicle Routing Problem with
  Occasional Drivers* — foundational VRPOD formulation.
- **Sampaio, Savelsbergh, Veelenturf, Van Woensel (2020)** — survey of crowdsourced
  freight delivery formulations and solution methods.
- **Cleophas, Cottrill, Ehmke, Tierney (2019)** — *Collaborative urban transportation*
  — landscape framing.

---

## Phase B extension plan

The current formulation approximates truck routing cost as $2 d_{0c}$ per customer.
Phase B will replace this with **explicit MTZ subtour-elimination** routing variables
and lift the model to 20-50 customers, benchmark against the Sampaio (2020) instance
set, and integrate with the agent-based crowd-shipper supply model in
[Crowd-Shipping-ABM](https://github.com/nauvalZulfikar/Crowd-Shipping-ABM-).

---

## Author

Nauval Zulfikar — MSc Business Analytics (Aston, 2024, 1:1), Distinction in **Decision Models**.
[Portfolio](https://nauvalzulfikar.vercel.app) · [GitHub](https://github.com/nauvalZulfikar)

## License

MIT.
