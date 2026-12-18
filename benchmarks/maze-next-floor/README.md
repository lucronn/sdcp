# Saving enough charge for the next maze floor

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
