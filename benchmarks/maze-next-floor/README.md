# Saving enough charge for the next maze floor

I kept the selected notebook. Reserving charge for the next floor reduced the April peak by **128 points** and tied the September score. Both score comparisons repeated on the same opening pictures. Each game ran for ten minutes. [All eight games, original pictures and decision receipts](results.json)

| Board | Run | Selected peak | Trial peak | Missed decisions, selected / trial |
|---|---|---:|---:|---:|
| April 17 | First | 352 | 224 | 0 / 4 |
| April 17 | Repeat | 352 | 224 | 0 / 1 |
| September 16 | First | 1,504 | 1,504 | 6 / 0 |
| September 16 | Repeat | 1,504 | 1,504 | 1 / 0 |

Each run had 2,999 scheduled decisions. The games recorded zero action errors. The table uses scores printed in the game. The organizer returned an empty raw score and wrote 0.0 in each local output row. [Criteria fixed before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7849907971)

On April the agents gave the same first 753 replies on identical pictures. At 150.8 seconds the trial skipped a flower and went straight to floor six with 10 charge. The selected agent caught the flower and arrived with 17. That attempt peaked at 108 for the trial and 126 for the selected agent. [First changed move and both outcomes](first-april.json)

![Two actual maze pictures show a flower chase that gained seven charge and a longer chase that cost two.](flower-detours.png)

The selected agent caught both flowers in these pictures. On floor five the detour cost four extra turns. On floor eight it cost thirteen. The same pickup left the agent ahead by seven charge on one floor and behind by two on the other. [Source pictures, pictured counters and path lengths](detours.json)

The VPS trial matched all 815 Mac actions and all 778 comparable boards and counters. Only two JPEGs had identical bytes. The Linux organizer hit its wall-time limit after 163.15 of the requested 200 game seconds. This covered the first changed turn on floor five. [Cross-host comparison](cross-host.json)

The agent had seen the profitable floor-five detour before. All 600 pictured cells matched an earlier visit, including the moving flowers. On that visit it started with 20 charge, dipped to 17 and reached the next floor with 25. The later selected run started with 12, dipped to 9 and reached it with 17. The first two arrows were in a different order. The last eight replies and nine pictured boards matched. A separate 65-second Linux run reproduced all eight sampled earlier pictures as the same tiles and HUD readings. [Earlier route and action receipts](prior-visit.json) · [Original earlier picture](prior-visit/816.jpg)

On one April retry the agent stood three steps from the stairs with 25 charge. It turned left toward a moving flower. That left a route to the exit with at most 20 charge from stationary pickups. It actually entered the next floor with 20. Crossing that floor with one charge left required 21. [Original April picture and receipt](../maze-reserves/current-april)

I built a trial that remembers the next room it actually saw and how much charge it needed to cross it. The trial checks that amount before making a detour. It still takes a flower in an adjacent square. If the same opening leads to different rooms, it stops using that prediction. [Participant patch](reserve.patch)

On the original picture, the extracted trial chose up and could leave with 22. I checked the pictured route, a broken receipt, two conflicting successors and an affordable detour. All four checks and 76 existing maze tests passed on both machines. The Mac and Linux rebuilt the same candidate notebook from the same parent. [Mac output](mac-tests.log) · [Linux output](linux-tests.log) · [Notebook identities](identity.json)

To reproduce the score and receipt checks from the published files, use Python with Pillow and Polars.

```sh
python benchmarks/maze-next-floor/compare.py
python benchmarks/maze-next-floor/detours.py
python benchmarks/maze-next-floor/cross_host.py
python benchmarks/maze-next-floor/revisit.py
```

To reproduce the policy check, start with the parent notebook identified in `identity.json` and a Python environment with Pillow.

```sh
python benchmarks/racing-reserve/build.py parent.ipynb trial.ipynb --evidence benchmarks/maze-next-floor
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py trial.ipynb trial-runtime f3a579d42db6151d55652b95925dbf7496c5223d4abca7ec0c5bcf2349279350
python benchmarks/maze-next-floor/check_policy.py trial-runtime -v
```
