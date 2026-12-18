# When the maze agent needs both batteries

The corrected agent picked up two batteries in **1.6 seconds**. The selected agent needed **4.4 seconds** from the same game picture. The shortcut helped when charge was scarce. Over the full April practice it scored **304** to the selected agent’s **352**.

![Both agents crossing the same room, with actual charge, nutrient and pickup counts](both/route-replay.gif)

The replay redraws each board from the recorded observations using tile art from the shared starting picture. Each panel stops when its agent reaches floor nine. The corrected trial took **7.8 seconds** to reach the stairs. The selected agent took **17.6 seconds**. [Paths on the original picture](both/battery-routes.png) · [Replay generator](replay_route.py)

| Ten-minute practice | Selected score | First trial | Corrected trial | Decisions received, selected / first / corrected |
|---|---:|---:|---:|---:|
| April 17 | 352 | 255 | 304 | 2,999 / 2,999 / 2,999 |
| September 16 | 1,504 | 1,504 | 1,504 | 2,998 / 2,998 / 2,990 |

Each full game scheduled 2,999 decisions. Both trials recorded zero action errors. The scores above are the highest scores visible in the game. The local organizer returned an empty score and wrote 0.0 to the output row. Neither trial beat 352 on April, so I kept the selected notebook on Mac and Linux. September produced no battery detours in either trial. [First results](results.json) · [Corrected results](both/results.json) · [Selected controls](../maze-next-floor)

The two Mac notebooks ran on separate organizer ports, with part of their schedules overlapping. I also opened the browser FPS on the VPS during the corrected Linux practice and the final part of the Mac September practice. September missed one scheduled decision in the first trial and nine in the corrected trial.

## The turn I got wrong

The agent tries a different route after it has seen the same two boards and arrow on an earlier visit, reached the next floor, and lost charge collecting food. Each new turn checks the current picture, the previous control’s receipt and the cost of reaching the batteries and stairs. [Participant patch](pairs.patch)

My first build checked the distance to the nearer battery. Going right changed the distances from three and four steps to four and three. I caught the error during play, kept both runs and registered the correction before testing it. The corrected build took that right turn. At the next fork, going right would have put **both** batteries another step away. The agent went up. It entered floor nine with **44 charge and 13 nutrients**. The selected agent arrived with **29 and 14**. [First route](battery-routes.png) · [Original criteria](https://github.com/lucronn/sdcp/issues/33#issuecomment-7854342812) · [Correction and criteria](https://github.com/lucronn/sdcp/issues/33#issuecomment-7854517200)

## When the detour paid

| April attempt | Charge after the usual route, forecast / actual | Minimum for the witnessed next floor | Selected peak | Corrected peak |
|---|---:|---:|---:|---:|
| Third | 29 / 29 | 21 | 315 | 255 |
| Fourth | 20 / 20 | 21 | 140 | 300 |
| Fifth | 29 / 29 | 21 | 352 | 304 |

On the third attempt both agents later saw the same 600 tiles on floor ten. The trial arrived with 24 charge and took two steps to floor eleven without eating. The selected agent arrived with nine, went left and collected two nutrients on the way out. Maze score is floor times nutrients. [Attempt-by-attempt decisions, pictures and counters](both/results.json)

I checked how often a previous crossing could tell the agent whether it would have enough charge. I used the first eligible forecast on each return visit in the two selected games. Of 65 forecasts, 59 had a comparable next room and witnessed exit. **54** predicted the exact charge. **58** correctly predicted whether it covered the room’s minimum. Only three predicted a shortage, and one of those was wrong. The arithmetic also matched a step-by-step replay over 3,150 starting balances. The next live test is to divert only when the usual route predicts a shortage. [Forecasts and observed exits](prior-forecasts.json) · [Recalculate them](forecast_check.py)

## Independent Linux runs

Both Linux practices requested 600 game seconds. The organizer’s wall clock ended each one early. The comparison counts ordinary controls on shared frames and separately checks the decoded tiles and counters when both machines could read them.

| April run | Game seconds reached | Matching controls | Matching boards and counters | Missing decisions / action errors | First arrival on floor nine after diversion |
|---|---:|---:|---:|---:|---|
| First trial | 333.1 | 1,665 / 1,665 | 1,591 / 1,591 | 0 / 0 | 45 charge, 13 nutrients |
| Corrected trial | 292.5 | 1,462 / 1,462 | 1,408 / 1,408 | 0 / 0 | 44 charge, 13 nutrients |

Seven route tests and 26 existing participant checks passed for each build on each host. [First Mac](mac-tests.log) · [First Linux](linux-tests.log) · [Corrected Mac](both/mac-tests.log) · [Corrected Linux](both/linux-tests.log) · [First Linux practice](linux.json) · [Corrected Linux practice](both/linux.json)

## Reproduce

The ledgers retain the original score pictures and the organizer’s output rows. The checker follows each actual issued arrow and its receipt, verifies the earlier matching crossing, measures the walk to each battery and reads the counters at the stairs. [Score and route checker](score.py) · [Mac and Linux comparison](linux_check.py)

With Python, Pillow and Polars installed, run these commands from the public checkout.

```sh
study=benchmarks/maze-battery-pairs
python "$study/forecast_check.py"
python "$study/score.py"
python "$study/score.py" --both
python "$study/linux_check.py"
python "$study/linux_check.py" --both
python "$study/draw.py"
python "$study/draw.py" --both
python "$study/replay_route.py"
```

To rebuild both participants, supply the selected notebook identified in the first build record. The first patch adds the within-game memory. The second changes the route check to compare both distances. [First build](identity.json) · [Correction](both/both.patch) · [Corrected build](both/identity.json)

```sh
study=benchmarks/maze-battery-pairs
python benchmarks/racing-reserve/build.py selected.ipynb first.ipynb --evidence "$study" --patch pairs.patch
python benchmarks/racing-reserve/build.py first.ipynb corrected.ipynb --evidence "$study/both" --patch both.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py corrected.ipynb runtime 7bcd97edd25be800f607efc641043013f26e9b304f78ece096357d196ae50eb5
python "$study/test_pairs.py" runtime --both -v
```
