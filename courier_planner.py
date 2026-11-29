"""
Mini-Courier Planner - Capstone for Design & Analysis of Algorithms (ETCCDA302)

Phases
  1. Design & data      : parcels, customers, graph (complete Euclidean graph)
  2. Prioritization     : stable merge sort + 0/1 knapsack dynamic programming
  3. Routes             : Dijkstra (own heap implementation) + nearest-neighbour TSP + 2-opt
  4. Performance        : per-step timing on small and large datasets, runtime chart
  5. Demo & tests       : self-tests, demo run on CSV datasets

Only matplotlib is needed beyond the Python standard library.

Usage
  python courier_planner.py                       # tests + demo + chart (default dataset)
  python courier_planner.py --data data/large     # demo on another dataset folder
  python courier_planner.py --generate 50 data/gen  # create a random dataset folder
  python courier_planner.py --test                # only run self-tests
"""

import argparse
import csv
import heapq
import math
import os
import random
import time
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")          # draw charts to file, no window needed
import matplotlib.pyplot as plt

DEPOT = 0                      # node 0 is the warehouse, NOT a customer
VEHICLE_CAPACITY = 10          # maximum total weight (kg) for one trip
DEFAULT_DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "small")


# ============================================================
# PHASE 1: Design & data
# ============================================================
def euclidean(p: Tuple[float, float], q: Tuple[float, float]) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


def build_graph(points: Dict[int, Tuple[float, float]]) -> Dict[int, Dict[int, float]]:
    """Complete weighted graph as an adjacency dict: graph[u][v] = distance."""
    graph = {u: {} for u in points}
    for u in points:
        for v in points:
            if u != v:
                graph[u][v] = euclidean(points[u], points[v])
    return graph


class CourierProblem:
    """Holds the depot, customer locations and parcels."""

    def __init__(self, depot_xy: Tuple[float, float] = (0, 0)):
        self.locations: Dict[int, Tuple[float, float]] = {DEPOT: depot_xy}
        self.parcels: List[dict] = []

    def add_customer(self, node_id: int, xy: Tuple[float, float]) -> None:
        self.locations[node_id] = xy

    def add_parcel(self, name: str, weight: int, deadline: int,
                   customer_id: int, value: int) -> None:
        if weight <= 0:
            raise ValueError(f"Parcel '{name}' must have weight > 0")
        if customer_id not in self.locations:
            raise ValueError(f"Parcel '{name}' refers to unknown customer {customer_id}")
        self.parcels.append({'name': name, 'weight': weight, 'deadline': deadline,
                             'customer_id': customer_id, 'value': value})

    def graph(self) -> Dict[int, Dict[int, float]]:
        return build_graph(self.locations)


def load_dataset(folder: str) -> CourierProblem:
    """Read customers.csv (customer_id,x,y) and parcels.csv (name,weight,deadline,value,customer_id)."""
    prob = CourierProblem()
    with open(os.path.join(folder, "customers.csv"), newline="") as f:
        for row in csv.DictReader(f):
            prob.add_customer(int(row["customer_id"]), (float(row["x"]), float(row["y"])))
    with open(os.path.join(folder, "parcels.csv"), newline="") as f:
        for row in csv.DictReader(f):
            prob.add_parcel(row["name"], int(row["weight"]), int(row["deadline"]),
                            int(row["customer_id"]), int(row["value"]))
    return prob


def save_dataset(prob: CourierProblem, folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "customers.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "x", "y"])
        for cid, (x, y) in prob.locations.items():
            if cid != DEPOT:
                w.writerow([cid, x, y])
    with open(os.path.join(folder, "parcels.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "weight", "deadline", "value", "customer_id"])
        for p in prob.parcels:
            w.writerow([p["name"], p["weight"], p["deadline"], p["value"], p["customer_id"]])


def random_instance(n_customers: int, seed: int) -> CourierProblem:
    """Random but repeatable dataset: one parcel per customer."""
    rng = random.Random(seed)
    prob = CourierProblem()
    for cid in range(1, n_customers + 1):
        prob.add_customer(cid, (rng.randint(0, 100), rng.randint(0, 100)))
        prob.add_parcel(f"P{cid}", rng.randint(1, 10), rng.randint(1, 30),
                        cid, rng.randint(50, 200))
    return prob


# ============================================================
# PHASE 2: Prioritization (merge sort) and box filling (knapsack DP)
# ============================================================
def priority_key(p: dict):
    """Earlier deadline first; for equal deadlines, higher value per kg first."""
    return (p['deadline'], -p['value'] / p['weight'])


def merge_sort(items: list, key) -> list:
    """Stable O(n log n) merge sort. Returns a new sorted list."""
    if len(items) <= 1:
        return items[:]
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(left[i]) <= key(right[j]):
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def knapsack_dp(parcels: List[dict], capacity: int) -> Tuple[List[dict], int]:
    """0/1 knapsack over ALL parcels. Weights must be integers.
    Returns (chosen parcels in input order, maximum total value)."""
    n = len(parcels)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        w_i = parcels[i - 1]['weight']
        v_i = parcels[i - 1]['value']
        for w in range(capacity + 1):
            dp[i][w] = dp[i - 1][w]                          # skip parcel i
            if w_i <= w and dp[i - 1][w - w_i] + v_i > dp[i][w]:
                dp[i][w] = dp[i - 1][w - w_i] + v_i          # take parcel i
    # Backtrack to find which parcels were taken
    chosen, w = [], capacity
    for i in range(n, 0, -1):
        if dp[i][w] != dp[i - 1][w]:
            chosen.append(parcels[i - 1])
            w -= parcels[i - 1]['weight']
    chosen.reverse()
    return chosen, dp[n][capacity]


# ============================================================
# PHASE 3: Dijkstra, nearest-neighbour TSP, 2-opt
# ============================================================
def dijkstra(graph, source: int, target: int) -> Tuple[List[int], float]:
    """Shortest path using a binary min-heap. Returns (path, distance)."""
    dist = {source: 0.0}
    prev = {}
    visited = set()
    heap = [(0.0, source)]
    while heap:
        d, u = heapq.heappop(heap)
        if u in visited:
            continue
        visited.add(u)
        if u == target:
            break
        for v, w in graph[u].items():
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    if target not in dist:
        return [], math.inf
    path = [target]
    while path[-1] != source:
        path.append(prev[path[-1]])
    path.reverse()
    return path, dist[target]


def nearest_neighbour(graph, start: int, stops: List[int]) -> List[int]:
    """Greedy tour: always go to the closest unvisited stop. Starts at `start`."""
    unvisited = set(stops) - {start}
    tour, cur = [start], start
    while unvisited:
        nxt = min(sorted(unvisited), key=lambda v: graph[cur][v])
        tour.append(nxt)
        unvisited.remove(nxt)
        cur = nxt
    return tour


def cycle_length(graph, tour: List[int]) -> float:
    """Length of the closed loop (last stop returns to the first)."""
    if len(tour) < 2:
        return 0.0
    return sum(graph[tour[i]][tour[(i + 1) % len(tour)]] for i in range(len(tour)))


def two_opt(graph, tour: List[int]) -> List[int]:
    """2-opt: reverse segments while it makes the loop shorter. Depot stays first."""
    best = tour[:]
    best_len = cycle_length(graph, best)
    n = len(best)
    improved = True
    while improved:
        improved = False
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                candidate = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                cand_len = cycle_length(graph, candidate)
                if cand_len < best_len - 1e-9:
                    best, best_len = candidate, cand_len
                    improved = True
    return best


# ============================================================
# PHASE 4: Performance testing
# ============================================================
def time_steps(n_customers: int, repeat: int = 3) -> Dict[str, float]:
    """Best-of-`repeat` time (seconds) for each major step on a random dataset."""
    prob = random_instance(n_customers, seed=n_customers)
    timings: Dict[str, float] = {}

    def best_time(name, fn):
        best, result = math.inf, None
        for _ in range(repeat):
            t0 = time.perf_counter()
            result = fn()
            best = min(best, time.perf_counter() - t0)
        timings[name] = best
        return result

    graph = best_time('Build graph', prob.graph)
    ordered = best_time('Merge sort', lambda: merge_sort(prob.parcels, priority_key))
    chosen, _ = best_time('Knapsack DP', lambda: knapsack_dp(ordered, VEHICLE_CAPACITY))
    best_time('Dijkstra (all stops)',
              lambda: [dijkstra(graph, DEPOT, p['customer_id']) for p in chosen])
    stops = [DEPOT] + [p['customer_id'] for p in chosen]
    best_time('NN + 2-opt TSP',
              lambda: two_opt(graph, nearest_neighbour(graph, DEPOT, stops)))
    return timings


def performance_chart(sizes=(5, 10, 20, 50, 100), path="performance_chart.png") -> Dict:
    results = {s: time_steps(s) for s in sizes}
    steps = list(results[sizes[0]].keys())
    plt.figure(figsize=(8, 5))
    for step in steps:
        plt.plot(sizes, [results[s][step] * 1000 for s in sizes], marker="o", label=step)
    plt.xlabel("Number of customers")
    plt.ylabel("Best time (milliseconds)")
    plt.title("Runtime of each algorithm step")
    plt.grid(True)
    plt.legend()
    plt.savefig(path, dpi=120)
    plt.close()
    return results


# ============================================================
# PHASE 5: Self-tests, demo and command line
# ============================================================
def run_tests() -> None:
    # Merge sort matches Python's sorted()
    data = [5, 3, 9, 1, 1, 7]
    assert merge_sort(data, lambda x: x) == sorted(data)

    # Knapsack: capacity 5, best is (2,3)+(3,4) = value 7
    items = [{'weight': 2, 'value': 3}, {'weight': 3, 'value': 4},
             {'weight': 4, 'value': 5}, {'weight': 5, 'value': 6}]
    _, value = knapsack_dp(items, 5)
    assert value == 7

    # Dijkstra: indirect path 0->2->1 (cost 2) beats direct 0->1 (cost 10)
    g = {0: {1: 10, 2: 1}, 1: {0: 10, 2: 1}, 2: {0: 1, 1: 1}}
    path, d = dijkstra(g, 0, 1)
    assert path == [0, 2, 1] and d == 2

    # 2-opt removes the crossing in a square and keeps all nodes
    gg = build_graph({0: (0, 0), 1: (10, 0), 2: (10, 10), 3: (0, 10)})
    bad = [0, 2, 1, 3]
    good = two_opt(gg, bad)
    assert cycle_length(gg, good) <= cycle_length(gg, bad)
    assert sorted(good) == [0, 1, 2, 3] and good[0] == DEPOT

    print("All self-tests passed.\n")


def demo(folder: str) -> None:
    prob = load_dataset(folder)
    graph = prob.graph()
    print("=" * 70)
    print(f"MINI-COURIER PLANNER  (dataset: {folder})")
    print("=" * 70)

    # Step 1: sort by priority
    ordered = merge_sort(prob.parcels, priority_key)
    print("\nStep 1 - Parcels by priority (deadline, then value per kg):")
    for rank, p in enumerate(ordered, 1):
        print(f"  {rank:>2}. {p['name']:<18} deadline={p['deadline']:>2}  "
              f"weight={p['weight']:>2} kg  value={p['value']}")

    # Step 2: knapsack over ALL parcels
    chosen, best_value = knapsack_dp(ordered, VEHICLE_CAPACITY)
    total_w = sum(p['weight'] for p in chosen)
    print(f"\nStep 2 - Best load for one trip (capacity {VEHICLE_CAPACITY} kg): "
          f"value {best_value}, weight {total_w} kg")
    for p in chosen:
        print(f"  - {p['name']}")
    if not chosen:
        print("  No parcels fit in the vehicle.")
        return

    # Step 3: individual shortest paths
    print("\nStep 3 - Shortest path from depot to each selected customer:")
    for p in chosen:
        path, dist = dijkstra(graph, DEPOT, p['customer_id'])
        print(f"  {p['name']:<18} path {path}  distance {dist:.2f}")

    # Step 3b: TSP route over the selected customers only
    stops = [DEPOT] + [p['customer_id'] for p in chosen]
    tour = two_opt(graph, nearest_neighbour(graph, DEPOT, stops))
    print(f"\nDelivery route (loop): {' -> '.join(map(str, tour + [DEPOT]))}")
    print(f"Total loop length: {cycle_length(graph, tour):.2f} units")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mini-Courier Planner")
    parser.add_argument("--data", default=DEFAULT_DATA, help="dataset folder")
    parser.add_argument("--generate", nargs=2, metavar=("N", "FOLDER"),
                        help="create a random dataset with N customers in FOLDER")
    parser.add_argument("--test", action="store_true", help="only run self-tests")
    parser.add_argument("--no-chart", action="store_true", help="skip the performance chart")
    args = parser.parse_args()

    if args.generate:
        n, folder = int(args.generate[0]), args.generate[1]
        save_dataset(random_instance(n, seed=n), folder)
        print(f"Dataset with {n} customers written to {folder}")
        return

    run_tests()
    if args.test:
        return
    demo(args.data)
    if not args.no_chart:
        print("\nRunning performance tests (a few seconds)...")
        performance_chart()
        print("Performance chart saved as 'performance_chart.png'")


if __name__ == "__main__":
    main()
