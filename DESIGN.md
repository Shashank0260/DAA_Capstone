# Phase 1 - Courier Problem Design

## 1. Problem
Given parcels (weight, deadline, value, destination) and customer locations, plan one delivery trip:
choose which parcels to load, order them by priority, find the shortest path to each customer, and
build a short delivery loop that visits the chosen customers and returns to the depot.

## 2. Data design
- **Parcel**: name, weight (kg, integer), deadline (day), value (points), customer_id.
- **Customer / node**: integer id, (x, y) location. Node 0 is the depot and is not a customer.
- **Graph**: a complete undirected graph. The edge weight between two nodes is their Euclidean distance.
  Stored as an adjacency dictionary `graph[u][v] = distance`.

## 3. How the algorithms work together
| Step | Input | Algorithm | Output |
|---|---|---|---|
| 1 | all parcels | merge sort with key (deadline, -value/weight) | priority order |
| 2 | sorted parcels, capacity 10 kg | 0/1 knapsack DP over all parcels | selected parcels (max value) |
| 3 | depot + selected customers | Dijkstra from depot to each customer | individual shortest paths |
| 4 | depot + selected customers | nearest-neighbour tour, then 2-opt | delivery loop and its length |

## 4. Why these techniques
- **Merge sort**: O(n log n) worst case and stable, so parcels with equal keys keep their input order.
- **0/1 knapsack DP**: each parcel is taken whole or not at all, and the DP finds the exact best load. Runtime is O(n × W).
- **Dijkstra**: finds shortest paths with non-negative edge weights in O((V+E) log V) using a heap.
- **Nearest neighbour + 2-opt**: TSP is NP-hard, so a fast approximation is used. Nearest neighbour gives a
  quick tour; 2-opt removes crossing edges and shortens it.

## 5. Assumptions and limits
- One vehicle and one trip. Parcels that do not fit are left for a later trip.
- Priority is used for delivery order and for the sort demonstration. The knapsack maximizes total value.
- Distances are straight-line. A real road network would need a sparse graph with intermediate nodes,
  and then Dijkstra would give non-trivial paths.
