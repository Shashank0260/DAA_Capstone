# Mini-Courier Planner (DAA Capstone, ETCCDA302)

A Python prototype that takes a list of parcels and delivery customers and produces:
1. parcels ordered by priority (merge sort),
2. the best load for one trip under a weight limit (0/1 knapsack DP),
3. the shortest path from the depot to each selected customer (Dijkstra, own heap implementation),
4. a delivery loop over the selected customers (nearest-neighbour TSP + 2-opt polish),
5. a runtime chart comparing each algorithm step on small to large datasets.

## Folder contents
| Path | Purpose |
|---|---|
| `courier_planner.py` | the whole program (all phases, tests, demo, chart) |
| `DESIGN.md` | Phase 1 design document |
| `data/small/` | sample dataset: 8 parcels, 8 customers |
| `data/medium/` | 10 customers (random, repeatable) |
| `data/large/` | 50 customers |
| `data/xlarge/` | 100 customers |
| `performance_chart.png` | runtime chart (generated) |
| `requirements.txt` | Python dependency |

## Setup
```
pip install -r requirements.txt
```
Python 3.8 or newer is required. No other packages are needed.

## How to run
```
python courier_planner.py                          # self-tests + demo on data/small + chart
python courier_planner.py --data data/large        # demo on another dataset
python courier_planner.py --data data/xlarge --no-chart
python courier_planner.py --test                   # only the self-tests
python courier_planner.py --generate 30 data/mine  # create your own random dataset
```

## Dataset format
`customers.csv`: `customer_id,x,y` (customer 0 is reserved for the depot, which is at (0,0)).
`parcels.csv`: `name,weight,deadline,value,customer_id` (weight must be a whole number > 0).

To use your own data, create a folder with these two files and pass it with `--data`.

## Expected output (small dataset)
- Best load for a 10 kg trip: value 430 (Urgent Box, Documents, Books, Fragile).
- The delivery loop is `0 -> 1 -> 3 -> 8 -> 5 -> 0` with a total length of about 265.54 units.

