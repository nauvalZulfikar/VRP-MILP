"""Toy instance generator for the VRPOD problem.

Generates Birmingham-inspired Euclidean instances with customers, depot,
and occasional driver routes.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

import numpy as np


@dataclass
class CrowdShipper:
    id: int
    origin: tuple[float, float]
    destination: tuple[float, float]
    detour_budget_km: float
    rate_per_km: float


@dataclass
class Instance:
    depot: tuple[float, float]
    customers: list[tuple[float, float]]
    demands: list[int]
    n_trucks: int
    truck_capacity: int
    truck_cost_per_km: float
    crowd_shippers: list[CrowdShipper]
    name: str = "toy"

    def n_customers(self) -> int:
        return len(self.customers)

    def all_nodes(self) -> list[tuple[float, float]]:
        return [self.depot] + self.customers


def euclidean(a: tuple[float, float], b: tuple[float, float]) -> float:
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def detour_for(shipper: CrowdShipper, customer: tuple[float, float]) -> float:
    direct = euclidean(shipper.origin, shipper.destination)
    via = euclidean(shipper.origin, customer) + euclidean(customer, shipper.destination)
    return via - direct


def toy_instance(seed: int = 42) -> Instance:
    """Generate a Birmingham-inspired 8-customer instance."""
    rng = random.Random(seed)

    depot = (5.0, 5.0)
    n_customers = 8
    customers = [
        (rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(n_customers)
    ]
    demands = [1] * n_customers

    crowd_shippers = [
        CrowdShipper(
            id=m,
            origin=(rng.uniform(0, 10), rng.uniform(0, 10)),
            destination=(rng.uniform(0, 10), rng.uniform(0, 10)),
            detour_budget_km=rng.uniform(2.0, 4.0),
            rate_per_km=rng.uniform(0.6, 1.2),
        )
        for m in range(3)
    ]

    return Instance(
        depot=depot,
        customers=customers,
        demands=demands,
        n_trucks=2,
        truck_capacity=5,
        truck_cost_per_km=1.0,
        crowd_shippers=crowd_shippers,
        name="toy-8c-2t-3cs",
    )
