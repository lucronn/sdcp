# Four games never got past the start screen

I scored in **two of six new games** with revision 11. Revision 10 got the same two. My Kaggle entry, #389, scored in none of these local games. The target was at least four, one higher score than revision 10 and zero lower scores. I missed it.

Both revisions made the same 894 decisions and saw the same 3,576 frames. Four games spent the full 30 seconds on the start screen. I replayed individual observations to see what stopped them.

[Six unfamiliar games](../../../media/practice-demos/action-roles/fresh.mp4) · [Six rematches](../../../media/practice-demos/action-roles/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8184663077) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8184746016) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows entry and first point in seconds, then score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 10 | Revision 11 |
| --- | --- | --- | --- |
| Dawn Span | 0.45 / – / 0 | idle | idle |
| Pocket Press | idle | idle | idle |
| Ember Drift | idle | idle | idle |
| Mesa Four | – / – / 0 | idle | idle |
| Tide Stones | 0.45 / – / 0 | 0.45 / 0.95 / 8 | 0.45 / 0.95 / 8 |
| Copper Sweep | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- [Tide Stones](fresh/discs-596.jpg) showed SDCP ahead 39–15 when time ran out. The game was still in progress. SDCP sent 27 clicks. The judge confirmed eight legal captures and stopped counting there.
- [Copper Sweep](fresh/field-596.jpg) credited one click. It uncovered four of the 78 safe tiles together. SDCP made no further move.
- [Pocket Press](fresh/drag-596.jpg) showed Space. SDCP recognized the key and skipped all 149 turns. I removed “and release” from “Press and release Space” in a replay of the first observation. It pressed Space.
- [Mesa Four](fresh/columns-596.jpg) showed Enter. SDCP recognized that too. I removed “Wait for the computer’s reply before your next move” from the replay. It pressed Enter. The instruction to wait applied to the second move.
- [Dawn Span](fresh/runner-596.jpg) asked for Space. SDCP got that from the instructions. Its picture reader missed “Press SPACE to run” at the bottom.
- [Ember Drift](fresh/aim-596.jpg) showed a white Play triangle. The player skipped every turn. I ran its button detector separately and it found Play at (320, 228). I changed “Each one earns a point” to “Each hit earns a point” on the same opening frame. It clicked the center of the triangle.

Those wording changes test only the first decision. The scores above use the original instructions throughout.

I checked all 10,728 camera frames, including matching pictures until the first different input, and 2,664 action receipts. All 2,682 decisions replayed exactly. The slowest reply took 61.570 ms across all three players and 54.358 ms for revision 11. Each had a 200 ms budget.

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across the eleven rounds the 66 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 10](fresh/reference-replay.json) · [Replay revision 11](fresh/trial-replay.json)

Copper Sweep failed to load during the scripted control. Chromium already uses the name `top`. The author renamed that variable to `boardTop`. I verified the four replacements, kept the failed run and repeated only that control before registration. All six controls scored within 2.4 seconds.

## Same pictures, different instructions

The new and previous players started correctly on the same 19 prompts out of 24. Both missed two ways to start the runner, one description of the delivery key, one way to click Play and one way to accept the default board. All three players waited in every one of the 24 cases that required waiting. I checked all 528 instruction pairs across the eleven rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 2 | 0 | 0 | 1 | 1 | 1 |
| [Revision 10](reference-openings.json) | 2 | 3 | 3 | 3 | 4 | 4 |
| [Revision 11](trial-openings.json) | 2 | 3 | 3 | 3 | 4 | 4 |

## Six rematches

I used [the previous six games](../recovery/) to diagnose the four failures. I kept the original recordings for both earlier players. Revision 11 scored in all six games, won four and tied two against revision 10, and beat #389 in all six.

| Game | #389 | Revision 10 | Revision 11 |
| --- | --- | --- | --- |
| Dusk Express | idle | 0.45 / 2.70 / 8 | 0.45 / 2.70 / 8 |
| Sorting Office | idle | 0.45 / – / 0 | 0.45 / 1.75 / 8 |
| Ember Tide | idle | 0.55 / – / 0 | 0.55 / 1.15 / 8 |
| Kiln Four | – / – / 0 | – / – / 0 | 0.45 / 1.30 / 6 |
| Sable Sound | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 0.95 / 8 |
| Basalt Watch | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- [Sorting Office](rematch/drag-596.jpg) went from zero to 21 deliveries. The controls gave the direction of the drag. SDCP now checks the object and destination against the goal even when the sentence names the destination first. I also caught a case where a contradictory goal sent the ball the wrong way. [Delivery tests](test_direction.py)
- [Ember Tide](rematch/aim-596.jpg) went from one click on Play to 72 hits in a row. The player checks which moving objects earn points and keeps track of the color to avoid. One test uses a synthetic crossing hazard. [Aiming tests](test_aim.py)
- [Sable Sound](rematch/discs-596.jpg) showed a 57–6 lead with one empty cell. The player could already read the board. It needed to work out which side it was playing from the order of the words. [Disc tests](test_discs.py)
- In Kiln Four, SDCP used to click a column on the start screen. It recognized the Enter prompt this time and [won on move six](rematch/columns-172.jpg). The next board appeared and it stopped there. [Column tests](test_columns.py) · [Last frame](rematch/columns-596.jpg)

The game counters keep going after the comparison reaches eight. Dusk Express and Basalt Watch had the same scores as revision 10, with [11 crates cleared](rematch/runner-596.jpg) and [one safe square](rematch/field-596.jpg).

[Rematch scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Replay](rematch/trial-replay.json) · [Rematch film receipt](rematch.json) · [First attempt film receipt](fresh.json)

## Checks that failed during development

I initially used two pictures with the same ball and square to test a change in their locations. I switched to a later frame and checked that both positions actually changed. An early build lost a previously correct delivery when the controls also contained the goal. I brought back that case and added a test.

One reply took 217.59 ms while I ran the 96-opening audit alongside several other tests. That exceeded the 200 ms budget. I reran the same audit in isolation. It reproduced all 3,230 calls and peaked at 39.61 ms. The independent first attempts have their own timing measurements above.

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the tenth revision, rebuilt below. Run from this folder. The [patch](bindings.patch) applies to the tenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,164,508 bytes. The offline upload measured 1,042,675 bytes, leaving 5,901 bytes below the limit. [Serialization receipt](serialization.json)

The player passed 1,112 installed tests, 230 regressions and 361 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The ten earlier prompt sets are development data. It got 226/240 correct starts on those and held back on all 240 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 10. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../recovery/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../recovery/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../recovery/prepare.py new ../.. ../recovery/build.json "$out/tenth"
python -I -B "$out/tenth/archive.py" unpack ../recovery/fresh/cameras "$out/tenth"
for test_name in direction discs aim columns
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/tenth" "$out/bindings-$test_name-tests.json"
    cmp "bindings-$test_name-tests.json" "$out/bindings-$test_name-tests.json"
done
for role in ranked reference trial
do
    case "$role" in
        ranked) player_book="$RANKED" ;;
        reference) player_book="$reference" ;;
        trial) player_book="$book" ;;
    esac
    python -I -B ../openings.py ../.. "$KIT" "$player_book" prompts "$out/$role-openings.json"
    python -I -B - "$role-openings.json" "$out/$role-openings.json" <<'PY'
import json, sys
from pathlib import Path

def untimed(row):
    row.pop("ms", None)
    return row

before, after = [json.loads(Path(p).read_bytes(), object_hook=untimed) for p in sys.argv[1:]]
assert before == after
PY
done
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=8bec814397ce1b25c9488f3936ada683ae8089105e59d7e8014d20957f644950
        folder=rematch
    else
        pin=9c85cba60c593ab2f36c1416b460696b288f71fec360bb81220ae55ff2ee5eb4
        folder=fresh
    fi
    python -I -B prepare.py "$series" ../.. build.json "$lab"
    python -I -B "$lab/archive.py" unpack "$folder/cameras" "$lab"
    cp "$folder/registration.json" "$lab/"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
    python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
    cmp "$folder/controls.json" "$lab/controls.json"
    cmp "$folder/results.json" "$lab/results.json"
    for role in ranked reference trial
    do
        case "$role" in
            ranked) player_book="$RANKED" ;;
            reference) player_book="$reference" ;;
            trial) player_book="$book" ;;
        esac
        python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$player_book" "$lab/$role-replay.json" --registration "$pin"
        python -I -B - "$folder/$role-replay.json" "$lab/$role-replay.json" <<'PY'
import json, sys
from pathlib import Path
before, after = [json.loads(Path(p).read_bytes()) for p in sys.argv[1:]]
for report in (before, after):
    report.pop("native")
assert before == after
PY
    done
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$folder.mp4" --series "$series" --registration "$pin" > "$out/$folder.json"
    cmp "../../../media/practice-demos/action-roles/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
