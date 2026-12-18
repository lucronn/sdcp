# A longer memory for the maze

I kept the selected notebook. The longer-memory trial scored **270** on April 17 and **1,504** on September 16. On the third April attempt the new route helped raise the score from 99 to 154 compared with the previous trial. On the second attempt a detour dropped it from 285 to 117. [Full games, score pictures and input receipts](results.json)

| Ten-minute practice | Selected peak | Previous trial | Longer memory | Scheduled decisions delivered |
|---|---:|---:|---:|---:|
| April 17 | 352 | 285 | 270 | 2,994 / 2,999 |
| September 16 | 1,504 | 1,600 | 1,504 | 2,999 / 2,999 |

Both trial games had zero action errors. September reached its peak before the first long-memory lookup. Ten later route forecasts reached an observable exit, including repeated forecasts for the same crossing. All seven distinct exits matched the predicted charge. The last forecast was still in progress when time ran out. The practice scores above were read from original game pictures. The organizer returned an empty raw score and wrote 0.0 to both local output rows. [Score and route verification](measure.py)

On floor six the maze agent had seen a way to collect three nutrients. The route took 56 decisions and its previous memory held 32. I increased the limit to 64 and let the agent check its memory when it was about to go straight to the stairs. A remembered route must have beaten the stationary route on an earlier visit, after adjusting for the charge available now. [Participant change](longer.patch) · [Criteria published before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7853119062)

![Earlier and returning paths on the original floor-six and floor-eight pictures, with the predicted and actual exit balances.](route-comparison.png)

On the third April attempt the extended memory predicted **35 charge** at the next floor. The agent arrived with **35** and three more nutrients. The previous trial arrived with **14** from the same two pictured boards and starting counters. On the return the agent used all **29 arrows** from the earlier visit. One extra wait put it at the stairs 0.2 seconds later. [Turns, input receipts and observed crossings](results.json)

The participant stopped following its stored sequence after 35 matching decisions. The earlier visit had sent a second up arrow while the player was still pictured in the same square. This time it waited. Collapsing repeated readings left the same 33 board and relative-counter states on both visits, including the start and exit. [How the comparison handles repeated pictures](measure.py)

Floor eight gave a different result. The agent expected **29 charge** but arrived with **22**. The first disagreement was another wait. This time the route through the room changed. In the preceding trial it had entered floor eight with the same charge and finished with **38**. [Original pictures, prior decisions and room exits](results.json)

At the pause, the agent had collected all the nutrients it expected. Six seconds later, four consecutive pictures and the preceding three controls matched its earlier floor-eight visit again. Two down arrows had taken it to the stairs. That finish could still deliver 29 charge. It went left, reducing the best exit using stationary pickups to 27. On floor six it preserved the promised 35 for the rest of the crossing. The next test is whether the agent can recognize when it has rejoined the end of a route after a pause. [Both pauses, the four matching pictures and the earlier finish](after-wait.json)

## Reproduce

The Linux organizer reached its wall-time limit at 285.35 of the requested 480 game seconds. The first 1,411 decisions matched the Mac on actions, decoded boards and counters. That covered both routes in the figure. Linux also arrived with 35 charge on floor six and 22 on floor eight. [Cross-host decisions and stopping point](linux.json)

The frozen candidate consumes only the game pictures and the organizer’s action receipts. A separate recorder writes out the chosen routes. The six policy tests cover the exact prior floor-six decision, an unrelated move, a room with no previous crossing, an adjacent flower, a changed picture and a failed receipt. [Mac tests](mac-tests.log) · [Linux tests](linux-tests.log) · [Notebook and participant hashes](identity.json)

With Python, Pillow and Polars installed, run the following from the public checkout.

```sh
study=benchmarks/maze-long-crossings
python "$study/measure.py"
python "$study/guest.py"
python "$study/after_wait.py"
python "$study/draw_paths.py"
```

To test the participant, supply the parent notebook identified in `identity.json`.

```sh
study=benchmarks/maze-long-crossings
python benchmarks/racing-reserve/build.py parent.ipynb trial.ipynb --evidence "$study" --patch longer.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py trial.ipynb runtime afc3db2736fe5bf923f1c01e003cd1b03306179bf3e3f9dbd82a93b60553e26c
python "$study/check_policy.py" runtime -v
```
