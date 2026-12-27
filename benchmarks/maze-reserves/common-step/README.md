# Move while the screen catches up

The maze can accept a key before the robot moves on screen. I used that gap to send the next key when it took the robot one square closer to **every** place the flower could move. I tried it even when two routes were equally short.

[Watch the 37-second comparison](https://lucronn.github.io/sdcp/#replay-11904f0812dff702) · [Original MP4](../../../media/practice-demos/maze-common-step/the-next-step.mp4) · [Player change](approach.patch)

## Three higher scores and a tie

I played the selected notebook and the trial once each on four new Blarglike boards. Each had four game minutes on Ubuntu. The game multiplies food by floor. I kept each player’s best visible score across all attempts, including four restarts.

| Layout | Current SDCP | Early moves | Change | Time to match or beat current, current → trial | Confirmed early moves | With a fork |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Dec 11 | 1,215 | 1,288 | +73 | 238.8 → 234.8 s | 37 | 22 |
| Dec 12 | 405 | 416 | +11 | 234.2 → 239.6 s | 19 | 16 |
| Dec 13 | 1,519 | 1,568 | +49 | 238.8 → 233.2 s | 36 | 21 |
| Dec 14 | 900 | 900 | 0 | 186.0 → 184.6 s | 41 | 29 |

On Dec 13, both players pressed Down at 3.6 seconds. At 3.8 seconds the pictures still matched. The trial pressed Right. The current player waited until 4.0. The trial collected the flower at 4.6 seconds, the current player at 4.8. Both eventually collected 49 food. The trial reached floor 32 with three seconds left. The current player finished on floor 31.

On Dec 12 the trial needed **5.4 seconds longer** to beat 405. It jumped to 416 with 0.4 seconds left. On Dec 14 the trial reached 900 sooner, then both players ran out of charge and restarted. The trial gained time on that board and earned the same peak score.

I checked all **133** early keys against the next two pictures and the movement receipts. The robot landed on the second square 109 times and collected a flower 24 times. On 88 moves there was more than one shortest path for at least one possible flower position. One more pair was planned on Dec 14. At 28.8 seconds a tile that had looked open read as a wall, so SDCP held back the second key.

All 9,592 decisions matched on replay. I checked 9,584 acknowledgments because each game ends before the last reply gets a receipt. The trial passed the [registered practice criteria](protocol.md). These scores cover the whole change, including the 45 moves without a fork. Kaggle’s saved copy reproduced all 28,296 decisions. I selected this build for the contest. [Qualification](qualification.md) · [Previous player](../../falling-blocks/first-shift/selection.json)

## How to check it

The [first Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52140250783) is red. All eight games finished. The old checker then rejected the four trial recordings because it still required one unique arrow. I added an [explicit option](candidate.json) for this trial and checked those same four recordings again. The default checker still requires a unique route. I kept the first scores, including every restart.

The [archive index](series-archives.json) records each original job and artifact digest. For the trials, [restore_audit.py](restore_audit.py) checks the original archive, player, kit and test log, then runs only the audit and packaging steps. Each camera retains its original bytes. [Download the recordings](https://github.com/lucronn/sdcp/releases/tag/maze-common-step) · [Route tests](test_route_check.py)

The [Ubuntu replay](../../../.github/workflows/replay-common-step.yml) rebuilds both notebooks, checks the seven native libraries, runs the installed suites and compares a fresh measurement with [results.json](results.json). With those installations and the same kit, run these commands from this directory. The checker downloads a camera at a time.

```sh
python -B test_route_check.py
python -B check_steps.py "$CACHE" "$KIT" "$PARENT_INSTALLED" "$TRIAL_INSTALLED" > replayed.json
diff -u results.json replayed.json
python -B show_step.py "$CACHE" dec13 the-next-step.mp4
```

[Registered conditions](https://github.com/lucronn/sdcp/blob/2de75da3b88c90d5e3b55dd1815c2dead431eb20/benchmarks/maze-reserves/common-step/protocol.md) · [Independent route check](route_check.py) · [Film frames and checksum](film.json) · [Issue 336](https://github.com/lucronn/sdcp/issues/336)
