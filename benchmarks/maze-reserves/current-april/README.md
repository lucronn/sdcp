# Where the April maze ran out of charge

The selected contest notebook scored **352 points** in a fresh ten-minute Blarglike game. An early notebook scored 252 on this April 17 board. The later reserve-aware notebook also reached 352. The opening JPEG and its independently decoded 600 tiles match the original April run. The current notebook answered all **2,999** scheduled decisions with zero action errors. The visible HUD supplies the score. The organizer's local gateway wrote 0.0 and supplied no raw score. [Attempt pictures and results](results.json) · [Earlier April notebooks](../comparison.json)

| Attempt | Highest pictured score | Floor at that score | Ending |
| ---: | ---: | ---: | --- |
| 1 | 224 | 14 | Out of charge |
| 2 | 126 | 9 | Out of charge |
| 3 | 315 | 15 | Out of charge |
| 4 | 140 | 10 | Out of charge |
| 5 | 352 | 16 | Out of charge |
| 6 | 2 | 1 | Game clock ended |

The verifier reads the counters again from each original opening, peak and depletion picture. Each of the five restarts has a recorded R key, a matching accepted receipt and a fresh pictured opening. [Full game journal](run.json.gz) · [Organizer result row](submission.parquet)

## A choice on the second attempt

![Diagram of the recorded floor-eight board and the charge available at the exit after each legal first move](floor-eight.png)

At **185.4 seconds** the agent had 25 charge, 13 nutrients and three steps to the stairs. Its left move took it four steps away with 24 charge. Up or right would have moved one step closer. Following the shortest path from either square would have left 22 charge at the stairs. Both moving flowers were at least five steps away. No stationary batteries remained on this floor. The previous reserve-aware notebook made the same left move on a byte-identical JPEG and produced the same later picture. [Earlier notebook's April actions](../apr-trial.csv.gz)

The detour earned a nutrient. At 188.2 seconds the HUD showed 14 nutrients and 29 charge. At 191.2 seconds the player entered floor 9 with 20 charge. Its stairs were 20 steps away, the nearest battery was 24 steps away and the nearest flower was 23. A route using stationary batteries needed **21 charge** to finish with one left. The attempt ran out at 199.2 seconds. The best of the six attempts supplies the episode score, so improving this particular retry still needs a full-game comparison. [Route calculations and input receipts](results.json) · [Contest development issue](https://github.com/lucronn/sdcp/issues/33)

I replayed the first 200 seconds with the same notebook and recorded its reserve rule at this turn. All 999 original pictures and moves matched. The rule had 13 openings in memory and wanted to leave floor 8 with **43 charge**. The player had 25, a direct route could deliver 22, and the rule approved left. The next trial can test whether to preserve enough charge for the very next floor when the longer-term target would require catching flowers. [The actual reserve decision](decision.json) · [Original picture before the move](route/563c04d3d0094c59db74aac63afe3d4bb3cd9452c1b809f8943a572e1944ce94.jpg) · [Original picture after the move](route/81157973ee9034ab3af2f6aea20be8999d73f631f226a48e1363cd51b98163c7.jpg)

## Reproduce

Run from the public repository with Python, Pillow and Polars. The first check verifies the full game. The second checks the shorter replay of the same decision.

```sh
study=benchmarks/maze-reserves/current-april
python "$study/verify.py"
python "$study/route_replay.py"
```

For another trial, use the selected notebook starting `5b1da6db`, the contest practice project and the organizer kit. The full game uses the existing practice recorder. The second command retains the five original pictures around the turn and records the participant's own reserve decisions.

```sh
export LP_NUM_THREADS=1 POLARS_MAX_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python "$PROJECT/practice_notebook.py" "$SELECTED" full-run --official "$OFFICIAL" --game blarglike --minutes 10 --practice-date 2026-04-17 --hash-frames --reuse-tool-catalog --maze-motion
python "$study/capture.py" "$PROJECT" "$OFFICIAL" "$SELECTED" short-replay
```
