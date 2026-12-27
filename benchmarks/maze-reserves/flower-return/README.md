# Up again?

My maze player walked up, came back and was about to go up again. I gave it a reason to turn right. That one decision saved 1.2 seconds on this floor. By the end of the game it had **93 more points than the previous trial** and **31 more than the current notebook**.

[Watch the 28-second comparison](../../../media/practice-demos/maze-flower-return/one-turn.mp4) · [Checked scores and landings](results.json) · [Original cameras and notebook](https://github.com/lucronn/sdcp/releases/tag/maze-flower-return) · [Issue 317](https://github.com/lucronn/sdcp/issues/317)

## The first four minutes

| November 26, 2035 practice | Reached floor 13 | Nutrients there | Charge there | Best score |
| --- | ---: | ---: | ---: | ---: |
| Current notebook | 98.8 s | 16 | 15 | 31 × 43 = 1,333 |
| Earlier short exit | 93.6 s | 15 | 20 | 31 × 42 = 1,302 |
| Battery detour | 100.4 s | 15 | 13 | 31 × 41 = 1,271 |
| New trial, Ubuntu | 99.2 s | 16 | 26 | 31 × 44 = 1,364 |
| New trial, Mac | 99.2 s | 16 | 26 | 31 × 44 = 1,364 |

The [battery detour](../flower-detour/) and this trial made the same first 475 decisions. They saw the same picture at 95.2 seconds. The new player went right, landed at 95.6 and tapped Down against a wall. That kept it in place for one turn as the flower moved back into reach. It picked the flower at 96.4 seconds. The counter rose from 15 to 16 and the flower disappeared at 96.6. [First different reply](prefix.json) · [Original frame hashes](film.json)

I changed one fallback in the route planner. When two steps cost two units of charge and lead back to the same junction, it checks for a better approach to a nearby flower. The wall has to be visible. Even if the flower gets away, the route must leave more than 14 charge at the exit. The planner sends one key and checks the next picture. [Decision code](return.patch) · [Six focused tests](test_flower_return.py)

The rule changed one decision in the entire game. The new player entered floor 13 one nutrient ahead of the battery trial, floor 30 two ahead and floor 31 three ahead. The score multiplies floor by nutrients. [Full player replay](trace.json)

## Verification

Both installations passed 1,052 tests and used 102 verified organizer files. The first Mac and Ubuntu games used seed 1899057164. Every JPEG differed across machines. All 1,199 recognized boards, counters and replies matched, including the points when a counter was unavailable. Each camera reproduced all 1,199 replies, with 1,198 confirmations in later pictures. The three earlier Ubuntu controls use the same opening and seed. [Test conditions set before the run](protocol.md) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52094840620) · [Recording index](archives.json)

## Reproduce

Use Python 3.12, the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), GitHub CLI, Zstandard, libjpeg, C and C++ compilers and FFmpeg. Run these commands from this directory. Keep each release's recordings in a separate folder.

```sh
python -B review.py controls previous macassets ubuntuassets > checked.json
diff -u results.json checked.json
python -B replay.py ubuntu ubuntuassets checked-ubuntu
python -B replay.py mac macassets checked-mac --packages checked-ubuntu/packages
diff -u trace.json checked-ubuntu/trace.json
diff -u trace.json checked-mac/trace.json
python -B prefix.py checked-ubuntu/packages/trial/installed checked-ubuntu/packages/trial/kit nov26 previous
python -B record.py previous ubuntuassets one-turn.mp4
```

To rebuild, use the [battery trial's source archive](https://github.com/lucronn/sdcp/releases/tag/maze-flower-detour) and run `python -B build.py practice-source.tar.gz checked-ubuntu/packages/trial/kit rebuilt`. [Participant identity](package.json)

## Six four-minute games

I kept the [current notebook](../../ring-stacking/brief/selection.json). The trial won twice and tied four times. I’d required a win on at least one of the two new boards. Both players made exactly the same moves on those boards, right down to running out of charge four times on the last one. [Test conditions](protocol.md)

| November 2035 | Current | Trial | Difference | Repeat commands, current → trial |
| --- | ---: | ---: | ---: | ---: |
| 13 | 1,392 | 1,519 | +127 | 22 → 6 |
| 18 | 1,320 | 1,320 | 0 | 7 → 6 |
| 25 | 1,612 | 1,612 | 0 | 0 → 0 |
| 26 | 1,333 | 1,364 | +31 | 12 → 8 |
| 27, new | 1,632 | 1,632 | 0 | 4 → 4 |
| 28, new | 36 | 36 | 0 | 0 → 0 |

The trial includes the [earlier stair change](../nearby-exit/). That change had already gained the 127 points on November 13. The new flower rule changed one move across the six games, on November 26.

Across the 12 Ubuntu runs I checked 14,388 replies against the recordings and 14,376 confirmations on the following images. Both new pairs matched through all 1,199 pictures and commands per game.

The 36 is real. On November 28 both players restarted at zero charge after 49.2, 109.4, 166.8 and 235.8 seconds. On the third attempt the last step onto the stairs used the last unit of charge. The screen showed floor 5 and zero battery. The best score came on the fourth attempt, with nine nutrients on floor 4.

With the GitHub CLI, run `python -B series.py series-cache > checked-series.json` and `diff -u series-results.json checked-series.json`. The verifier checks the notebook, seed, opening images, shared pictures through the first changed command, recorded peak and every delivery receipt. Repeat counts use the [same definition as the earlier trial](../nearby-exit/check.py). [Scores and choices](series-results.json) · [Original files and hashes](series-archives.json) · [Run settings](series.json)

The [earlier run](https://github.com/lucronn/sdcp/actions/runs/52096133430) shows a failed upload. All three games and their replays finished. I recovered the three original archives from that run, verified their GitHub digests and checked the 12 published files. I [fixed the upload step](https://github.com/lucronn/sdcp/commit/def418ea3d7f492001cc5366debab408ca8dd487) before the [new games](https://github.com/lucronn/sdcp/actions/runs/52097519162).

## The same screen with two clocks

On November 26 both players stood next to the last flower with 43 nutrients and 40 charge. The two JPEGs were byte for byte identical. The trial got there 1.4 seconds earlier.

| Time left | Current player | Trial |
| ---: | --- | --- |
| 1.0 s | Right, toward the stairs | Right in replay |
| 2.4 s | Up in replay | Up, toward the flower |

I replayed each game up to that picture and swapped only the time left for that one decision. Both players switched arrows. In the original games the trial got the flower and reached floor 31 with 44 nutrients. The current player had 43. That’s the 31-point difference.

I repeated the check on November 13 with 88.8 and 91 seconds left. Both players stuck with their original arrows. Each replay stopped at the test decision. The scores come from the original runs. [Clock experiment](clock-results.json) · [Replay code](clock_probe.py)

To reproduce it, pass each player's own installed source and use a separate cache per player. Run both commands with `nov13` as well.

```sh
python -B clock_probe.py series-results.json nov26 selected "$selected" "$kit" selected-cache
python -B clock_probe.py series-results.json nov26 trial "$trial" "$kit" trial-cache
```

## Other games

The same notebook reproduced **19,904 recorded replies**. That covers 15,442 decisions from the [racing and starter recordings](../../racing-health/visible-bottom/replay_release.py), 3,338 from the [ring and mixed recordings](../../ring-stacking/brief/replay.py) and 1,124 from [six setup examples](../nearby-exit/instructions.py). I checked the request and action digests against the selected player. Use `--package ../flower-return/package.json` when running the setup check from `nearby-exit`. [Replay counts and digests](controls.json)

I also played all four public games on the Mac for 30 seconds each using the same date and seeds as the selected download. All 596 images and all 596 commands matched. Both players had zero input timeouts and the same four results. [Comparison](mac-stock-results.json) · [Mac archive](mac-stock-archive.json) · [Selected copy](../../ring-stacking/brief/mac-archive.json)

Run `python -B mac_stock.py stock-cache` to check the two archives. The script uses local copies when available and checks each download against its published hash.
