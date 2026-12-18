# Saving enough charge for the next maze floor

The first ten-minute April trial peaked at **224**. The selected notebook scored **352**. They made the same first 753 moves on identical pictures. At 150.8 seconds the trial skipped a flower and went straight to floor six with 10 charge. The selected agent caught the flower and arrived with 17. Four scheduled decisions went missing later in the trial. That triggers the paired repeat. [Every attempt, both next floors and the original input receipts](first-april.json)

![Two actual maze pictures show a flower chase that gained seven charge and a longer chase that cost two.](flower-detours.png)

The selected agent caught both flowers in these pictures. On floor five the detour cost four extra turns. On floor eight it cost thirteen. The same pickup left the agent ahead by seven charge on one floor and behind by two on the other. [Source pictures, pictured counters and path lengths](detours.json)

The VPS trial matched all 815 Mac actions and all 778 comparable boards and counters. Only two JPEGs had identical bytes. The Linux organizer hit its wall-time limit after 163.15 of the requested 200 game seconds. This covered the first changed turn on floor five. [Cross-host comparison](cross-host.json)

The agent had seen the profitable floor-five detour before. All 600 pictured cells matched an earlier visit, including the moving flowers. On that visit it started with 20 charge, dipped to 17 and reached the next floor with 25. The later selected run started with 12, dipped to 9 and reached it with 17. The first two arrows were in a different order. The last eight replies and nine pictured boards matched. A separate 65-second Linux run reproduced all eight sampled earlier pictures as the same tiles and HUD readings. [Earlier route and action receipts](prior-visit.json) · [Original earlier picture](prior-visit/816.jpg)

On one April retry the agent stood three steps from the stairs with 25 charge. It turned left toward a moving flower. That left a route to the exit with at most 20 charge from stationary pickups. It actually entered the next floor with 20. Crossing that floor with one charge left required 21. [Original April picture and receipt](../maze-reserves/current-april)

I built a trial that remembers the next room it actually saw and how much charge it needed to cross it. The trial checks that amount before making a detour. It still takes a flower in an adjacent square. If the same opening leads to different rooms, it stops using that prediction. [Participant patch](reserve.patch)

On the original picture, the extracted trial chose up and could leave with 22. I checked the pictured route, a broken receipt, two conflicting successors and an affordable detour. All four checks and 76 existing maze tests passed on both machines. The Mac and Linux rebuilt the same candidate notebook from the same parent. [Mac output](mac-tests.log) · [Linux output](linux-tests.log) · [Notebook identities](identity.json)

The two full-game score checks are April 17 and September 16. April must beat 352, September must match or beat the selected notebook on its own board, and both runs must cover all 2,999 decisions with zero errors. [Criteria posted before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7849907971)

To reproduce the policy check, start with the parent notebook identified in `identity.json` and a Python environment with Pillow.

```sh
python benchmarks/racing-reserve/build.py parent.ipynb trial.ipynb --evidence benchmarks/maze-next-floor
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py trial.ipynb trial-runtime f3a579d42db6151d55652b95925dbf7496c5223d4abca7ec0c5bcf2349279350
python benchmarks/maze-next-floor/check_policy.py trial-runtime -v
```
