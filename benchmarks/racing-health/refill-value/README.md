# Is another refill worth leaving the stripe?

At 24.2 seconds on road E the car had about **77% health**. The frozen refill reader steered left for four frames to collect a real blue square. The revised driver waits on that exact picture with the same keys queued. At 6.2 seconds on road F it sees **42% health** and keeps all four up inputs toward the refill. The native and portable route planners reproduced both decisions. [Both cameras and their controls](detour.json) · [Reproduce the substitutions](replay_detour.py)

The earlier driver prices pickups by the empty space in the health bar. This trial keeps the same value at or below half health. Above half it discounts the value smoothly. A three-quarters-full tank gives another refill half its previous value. All 714 installed tests passed. [Exact change](planner.patch) · [Notebook identities](builds.json) · [Test output](installed-tests.txt)

I replayed the new notebook on all **2,544** requests delivered to the previous reader in five Linux runs. **192 decisions changed**. All 329 decisions where the planner measured half health or less stayed the same. The lowest health reading on a changed decision was about 54%. [Every changed frame](archived-requests.json) · [Replay the same inputs](archived_requests.py)

## Eight Linux courses

Three notebooks each play the same eight courses, including three independently drawn roads. Each worker rotates the order and preserves the first attempts. The additional Mac F run uses both previously archived baseline runs. [Registered criteria](registration.md) · [Linux jobs](https://github.com/lucronn/sdcp/actions/runs/51270832745)
