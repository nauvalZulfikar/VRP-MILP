"""MILP formulation of VRPOD solved with scipy.optimize.milp (HiGHS).

Decision variables (in flattened order):
  z[k,c] for k in 0..K-1, c in 0..N-1   -> truck k delivers customer c
  y[m,c] for m in 0..M-1, c in 0..N-1   -> crowd-shipper m delivers customer c

Total variables = K*N + M*N, all binary.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import lil_matrix

from src.instances import Instance, detour_for, euclidean


@dataclass
class Solution:
    status: str
    objective: float
    truck_assignments: list[list[int]]
    crowdshipper_assignments: dict[int, int]
    detail: dict


def _build(instance: Instance, allow_crowdshippers: bool) -> tuple:
    N = instance.n_customers()
    K = instance.n_trucks
    M = len(instance.crowd_shippers) if allow_crowdshippers else 0

    n_z = K * N
    n_y = M * N
    n_vars = n_z + n_y

    def z_idx(k: int, c: int) -> int:
        return k * N + c

    def y_idx(m: int, c: int) -> int:
        return n_z + m * N + c

    cost = np.zeros(n_vars)
    for k in range(K):
        for c in range(N):
            cust = instance.customers[c]
            cost[z_idx(k, c)] = (
                instance.truck_cost_per_km * 2 * euclidean(instance.depot, cust)
            )
    infeasible_y: list[int] = []
    for m in range(M):
        shipper = instance.crowd_shippers[m]
        for c in range(N):
            cust = instance.customers[c]
            det = detour_for(shipper, cust)
            if det > shipper.detour_budget_km:
                cost[y_idx(m, c)] = 0.0
                infeasible_y.append(y_idx(m, c))
            else:
                cost[y_idx(m, c)] = shipper.rate_per_km * det

    constraints: list[LinearConstraint] = []

    A1 = lil_matrix((N, n_vars))
    for c in range(N):
        for k in range(K):
            A1[c, z_idx(k, c)] = 1
        for m in range(M):
            A1[c, y_idx(m, c)] = 1
    constraints.append(LinearConstraint(A1.tocsr(), lb=np.ones(N), ub=np.ones(N)))

    A2 = lil_matrix((K, n_vars))
    rhs2 = np.full(K, instance.truck_capacity, dtype=float)
    for k in range(K):
        for c in range(N):
            A2[k, z_idx(k, c)] = instance.demands[c]
    constraints.append(LinearConstraint(A2.tocsr(), lb=np.full(K, -np.inf), ub=rhs2))

    if M > 0:
        A3 = lil_matrix((M, n_vars))
        for m in range(M):
            for c in range(N):
                A3[m, y_idx(m, c)] = 1
        constraints.append(
            LinearConstraint(A3.tocsr(), lb=np.full(M, -np.inf), ub=np.ones(M))
        )

    integrality = np.ones(n_vars, dtype=int)
    ub = np.ones(n_vars)
    for idx in infeasible_y:
        ub[idx] = 0.0
    bounds = Bounds(lb=np.zeros(n_vars), ub=ub)

    return cost, constraints, integrality, bounds, N, K, M, z_idx, y_idx


def solve(instance: Instance, allow_crowdshippers: bool = True) -> Solution:
    cost, constraints, integrality, bounds, N, K, M, z_idx, y_idx = _build(
        instance, allow_crowdshippers
    )

    result = milp(
        c=cost,
        constraints=constraints,
        integrality=integrality,
        bounds=bounds,
        options={"disp": False, "time_limit": 30.0},
    )

    if not result.success:
        return Solution(
            status=f"infeasible: {result.message}",
            objective=float("inf"),
            truck_assignments=[[] for _ in range(K)],
            crowdshipper_assignments={},
            detail={"raw_message": result.message},
        )

    x = result.x
    truck_assignments: list[list[int]] = [[] for _ in range(K)]
    for k in range(K):
        for c in range(N):
            if x[z_idx(k, c)] > 0.5:
                truck_assignments[k].append(c)

    cs_assignments: dict[int, int] = {}
    for m in range(M):
        for c in range(N):
            if x[y_idx(m, c)] > 0.5:
                cs_assignments[m] = c

    return Solution(
        status="optimal",
        objective=float(result.fun),
        truck_assignments=truck_assignments,
        crowdshipper_assignments=cs_assignments,
        detail={
            "n_vars": len(x),
            "n_trucks_used": sum(1 for r in truck_assignments if r),
            "n_crowd_shippers_used": len(cs_assignments),
        },
    )
