# Nine barriers and four start screens

Revision 12 scored in **two of six unfamiliar games**. It matched revision 11 on all 894 decisions and all 3,576 camera frames. It beat my Kaggle entry #389 in two games and tied it in four. The target was four games with points, one win over revision 11 and zero losses. I missed the first two.

[Six unfamiliar games](../../../media/practice-demos/launch-conditions/fresh.mp4) · [Six rematches](../../../media/practice-demos/launch-conditions/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8185431152) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8185479020) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows entry and first point in seconds, then score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 11 | Revision 12 |
| --- | --- | --- | --- |
| Saltwind | 0.45 / – / 0 | 0.45 / 2.70 / 8 | 0.45 / 2.70 / 8 |
| Parcel Loom | idle | idle | idle |
| Beacon Drift | idle | idle | idle |
| Saffron Four | idle | idle | idle |
| Copper Moon | 0.45 / – / 0 | idle | idle |
| Sonar Shelf | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

SDCP cleared nine barriers in [Saltwind](fresh/runner-596.jpg). In [Sonar Shelf](fresh/field-596.jpg) it uncovered one safe square and left the other 66 alone.

I replayed the first decision on each of the four start screens with the same pictures and one change to the instructions. I kept the original scores.

| Game | What I changed | First action after the edit |
| --- | --- | --- |
| [Beacon Drift](fresh/aim-596.jpg) | Shortened “to begin your watch” to “to begin” | Clicked Play at (319, 215) |
| [Saffron Four](fresh/columns-596.jpg) | Replaced “before dropping another” with “before your next move” | Pressed Enter |
| [Copper Moon](fresh/discs-596.jpg) | Removed “Wait for white to reply before taking another turn.” | Pressed Space |
| [Parcel Loom](fresh/drag-596.jpg) | Replaced “open the workshop” with “start” | Still waited |

In Parcel Loom the new wording gave the reader the correct key. The picture check still missed the yellow Space label at the top of the screen.

All 18 first attempts supplied 596 pictures and 148 action receipts apiece. Each pair of cameras matched through the first different action. I replayed all 2,682 decisions exactly. The slowest reply took 56.379 ms against a 200 ms limit.

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across the twelve rounds the 72 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 11](fresh/reference-replay.json) · [Replay revision 12](fresh/trial-replay.json)

## Same pictures, different instructions

I kept the opening pictures fixed and tried 48 new instructions. Revision 12 got 18 of 24 starts right, including all 16 that revision 11 got. The two extra starts came from a runner and a delivery game. Both asked for a press and release of Space. All three players waited on all 24 instructions where starting would have been wrong. Across the twelve rounds I checked 576 pairs of instructions for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 0 | 1 | 1 |
| [Revision 11](reference-openings.json) | 1 | 3 | 3 | 2 | 3 | 4 |
| [Revision 12](trial-openings.json) | 2 | 4 | 3 | 2 | 3 | 4 |

## Six rematches

I used [the previous games](../bindings/) to develop the player, keeping the original recordings for #389 and revision 11. Revision 12 went from two games scoring to six. It beat revision 11 four times and tied twice. It beat #389 six times. Its slowest reply took 58.734 ms.

| Game | #389 | Revision 11 | Revision 12 |
| --- | --- | --- | --- |
| Dawn Span | 0.45 / – / 0 | idle | 0.45 / 2.40 / 8 |
| Pocket Press | idle | idle | 0.45 / 1.75 / 8 |
| Ember Drift | idle | idle | 0.55 / 1.35 / 8 |
| Mesa Four | – / – / 0 | idle | 0.45 / 1.30 / 6 |
| Tide Stones | 0.45 / – / 0 | 0.45 / 0.95 / 8 | 0.45 / 0.95 / 8 |
| Copper Sweep | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- In Dawn Span, the same key starts the round and jumps. SDCP waited for the start key to come back up, then jumped over 14 cones. [Last frame](rematch/runner-596.jpg) · [Runner tests](test_runner.py)
- In Pocket Press, the player had read “Press” as a second key. One key turned out to be plenty. It completed 21 deliveries. [Last frame](rematch/drag-596.jpg) · [Delivery tests](test_drag.py)
- In Ember Drift it found the Play symbol and hit 42 moving targets in a row. [Last frame](rematch/aim-596.jpg) · [Aiming tests](test_aim.py)
- In Mesa Four it understood that the instruction to wait for the computer applied after placing a disc. It won on its sixth disc and stopped at the next board. [Winning frame](rematch/columns-180.jpg) · [Last frame](rematch/columns-596.jpg) · [Column tests](test_columns.py)

The game counters keep going after the comparison reaches eight. The two ties came from [Tide Stones](rematch/discs-596.jpg) and [Copper Sweep](rematch/field-596.jpg).

[Rematch scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Replay](rematch/trial-replay.json) · [Rematch film receipt](rematch.json) · [First attempt film receipt](fresh.json)

## Checks that failed during development

The first build failed a test for short board instructions. It understood a wait after a drop only when it could also identify all the rules. I kept the drop and its immediately attached wait together. A separate instruction to wait still needs evidence that it applies to a later turn.

I also corrected a test that demanded four pictures for a static Play symbol. The existing reader needs a consecutive pair. I checked the pair and tested missing, stale and discontinuous observations. In one older runner replay the new timing moved two jumps one frame earlier. Seven other runner replays matched on every turn.

The Mac ran out of space unpacking older recordings. I preserved the failure, used APFS clones for identical local files and reran the original verifier. It checked 24,436 frames across 41 runs, reproduced 6,109 decisions and recorded zero late replies.

I left two old hashes in the reporting tools. The video renderer rejected the preceding scores and the combined verifier rejected the new registration. I checked the scores against the published copy and its Git history, and checked the registration against the one posted before play. I corrected the two hashes and used the same recordings.

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the eleventh revision, rebuilt below. Run from this folder. The [patch](launch.patch) applies to the eleventh player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,123,113 bytes. The offline upload measured 1,016,904 bytes, leaving 31,672 bytes below the limit. I used the existing source compression on four more helpers. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 403 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The eleven earlier prompt sets are development data. It got 256/264 correct starts on those and held back on all 264 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 11. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../bindings/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../bindings/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../bindings/prepare.py new ../.. ../bindings/build.json "$out/eleventh"
python -I -B "$out/eleventh/archive.py" unpack ../bindings/fresh/cameras "$out/eleventh"
for test_name in columns runner aim drag
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/eleventh" "$out/launch-$test_name-tests.json"
    cmp "launch-$test_name-tests.json" "$out/launch-$test_name-tests.json"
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
        pin=86bad5338acfddab36e61864abb487af2ab37cff6a59269fb3b37c4e2261670b
        folder=rematch
    else
        pin=f246ef26bd67edb42fccd88466c2842ff3c443a11258da49a20a8adbe10a1c04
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
    cmp "../../../media/practice-demos/launch-conditions/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
