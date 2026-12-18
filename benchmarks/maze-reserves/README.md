# Learning how much battery to save

The agent remembers the rooms it crossed before the battery ran out. It starts with the last room and works backwards. For each earlier room, it calculates how much charge it would need to reach the stairs with enough left for the next room. A completed visit also tells it how much charge it actually gained or spent there.

On a retry, it matches the visible walls, player, stairs and stationary batteries to an earlier opening. If a proposed step would cost it a reachable exit, it takes the affordable route. If it is already short, it can try to intercept a visible flower for more charge.

## Replay the checks

With Python 3.10 or later and Pillow, run this from the repository root.

```sh
python3 benchmarks/maze-reserves/verify.py
```

The checker reads the original JPEGs, recomputes the required charges, and pairs the first changed control with its receipt. To confirm a stationary pickup, it checks that the player moved onto a pictured battery, the charge changed by the expected amount and food stayed the same. It also checks the first picture on the next floor. The compressed ledgers give the frame, picture hash, key, receipt and pictured counters for every observed decision. [Comparison and original picture references](comparison.json) · [Previous notebook’s ledgers](../maze-exits)

I set the selection criteria before the trial. On the April maze the notebook had to enter floor 14 with enough charge for a route through its batteries, collect one, reach floor 15 and beat 252 points. On September it had to keep at least 264 points. Both ten-minute comparisons required complete decision grids and clean input delivery. [Progress log](../../PROGRESS.md)
