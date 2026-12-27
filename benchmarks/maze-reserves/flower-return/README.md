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

## Additional controls

Use the same [frozen trial](package.json) and [current notebook](../../ring-stacking/brief/selection.json) on every board. The comparison uses the pictured peak from the first 240 seconds. The date, game seed, first two maze pictures and common decision prefix must agree. Require 1,199 replayed replies and 1,198 subsequent confirmations with no missed inputs per game. Keep the first complete clocks. A failed or incomplete clock cannot count toward qualification.

For November 13, 18 and 25, run the new notebook against the [original selected games](../nearby-exit/archives.json). Verify the selected notebook digest on each control. For November 27 and 28 run both players independently using the regular camera and clock. These two dates are the new boards. A gain on a prior board cannot replace the required new-board gain. [Run settings](series.json)
