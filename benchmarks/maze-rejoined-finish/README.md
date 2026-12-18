# Two steps to the stairs

I kept the selected notebook. Its April peak is **352**. This trial scored **247** on April 17 and **1,504** on September 16. [Criteria published before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7853766729)

| Ten-minute practice | Selected | Previous trial | New trial | Decisions delivered |
|---|---:|---:|---:|---:|
| April 17 | 352 | 270 | 247 | 2,999 / 2,999 |
| September 16 | 1,504 | 1,504 | 1,504 | 2,997 / 2,999 |

The scores in the table are the highest values visible in the original game pictures. The organizer recorded 0 action errors across the two games. Its raw score field was empty and both local output rows contained 0.0. [Complete results and score pictures](results.json)

September reached 1,504 before the first missed decision. The agent used the new recovery rule zero times on that board. [Decisions, missing frames and pictured peak](results.json)

On the second April attempt, the maze agent stood two steps above the stairs with 31 charge. The previous agent went left. Nine arrows and 3.6 seconds later, it reached the next floor with 22 charge. The new agent went down twice and arrived in 0.8 seconds with 29. Both had 13 nutrients at the exit. That attempt peaked at 143 points, up from 117. On the third attempt the previous agent scored 154 and the new one scored 130. [Game pictures, issued controls and receipts](results.json)

![Player paths over the same original game picture. The previous agent's detour took nine arrows. The new agent reached the stairs in two.](finish.png)

The agent had already walked that finish earlier in the game. On the return it lost its place when a movement took an extra turn to appear. I gave it a way to pick up a paused route after it had collected the expected nutrients. It checks four successive board pictures, the counters and its last three controls. At the fork, exactly one point on the old route matched. All five board and counter readings from the fork through the exit matched the earlier route after adjusting for the starting charge. [Participant change](finish.patch) · [How the recorder checks both visits](score.py)

Linux matched the first **1,285** Mac decisions, including every decoded board and counter available for comparison. It reproduced the two-arrow finish at 29 charge. The organizer ended the Linux run at its wall-time limit after 257.1 of the requested 420 game seconds. [Linux decisions and original exit picture](linux.json)

## One charge short

The selected agent’s 352-point run reached floor 16 with two charge. The nearest battery was three steps away. On floor eight, another recorded run saw the same eleven boards leading to a choice between chasing a flower and heading toward two batteries. Both routes collected two nutrients. The battery-first route entered with nine less charge and still left with nine more. I’ll test that choice on the selected agent. [Both crossings, the last room and its pictured score](one-charge.json)

## Reproduce

The complete ledgers include the original pictured score peaks, the organizer's output rows and the image digest and input receipt for each decision. With Pillow and Polars installed, run the following from the public checkout.

```sh
study=benchmarks/maze-rejoined-finish
python "$study/score.py"
python "$study/guest_check.py"
python "$study/draw_finish.py"
python "$study/one_charge.py"
```

The frozen participant reads the game pictures and organizer receipts. The recorder captures its choices independently. To run the six policy checks, supply the parent notebook identified in the build record. [Notebook and source fingerprints](identity.json) · [Mac tests](mac-tests.log) · [Linux tests](linux-tests.log)

```sh
study=benchmarks/maze-rejoined-finish
python benchmarks/racing-reserve/build.py parent.ipynb trial.ipynb --evidence "$study" --patch finish.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py trial.ipynb runtime 44d47a4d9870e1848b4e2cbfbfb2a15bb28fd8e476ca50f499f9bf68f299becf
python "$study/check_policy.py" runtime -v
```
