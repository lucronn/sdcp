# Six scoring rematches and zero points on new games

I got a point in all six games I used for development and a second point in five. Then I froze revision 14. On six games written afterward it scored in **zero**. My target was four, with at least one win and no losses against revision 13.

[Six unfamiliar games](../../../media/practice-demos/continued-play/fresh.mp4) · [Six rematches](../../../media/practice-demos/continued-play/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8187468373) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8187525418) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows start, first point and second point in seconds, followed by score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 13 | Revision 14 |
| --- | --- | --- | --- |
| Bramble Dash | idle | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Garnet Dispatch | idle | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Echo Reef | idle | 0.55 / – / – / 0 | 0.55 / – / – / 0 |
| Sunset Stacks | idle | idle | idle |
| Pearl Basin | 0.45 / – / – / 0 | idle | idle |
| Ember Survey | – / – / – / 0 | 0.45 / – / – / 0 | 0.45 / – / – / 0 |

Revision 14 and revision 13 both started four games. They made the same 894 decisions on the same 3,576 frames. Three key presses, one click and 890 skips. My Kaggle entry #389 started one game and sat out four completely. All six comparisons against each player ended in ties. Nobody scored a first or second point.

I verified all 2,682 decisions, 10,728 camera frames and 2,664 receipts. The slowest reply took 62.367 ms against a 200 ms limit. The scripted control scored in every game.

## Where play stopped

In [Garnet Dispatch](fresh/drag-596.jpg), the player found the ball at (182, 250) and the square at (432, 176). Those are the exact coordinates the scripted control used to score. It rejected the sentence describing how a delivery earns a point. It then read a tip about finding the objects after they move as a reason to wait. It skipped the other 148 turns.

[Sunset Stacks](fresh/columns-596.jpg) told the player it was yellow and went first. It missed the second part, so it applied the instruction to wait for the computer before it had even pressed Enter.

The [Bramble Dash runner](fresh/runner-36.jpg) used Space to start, then skipped 148 turns. It missed that the fox ran automatically. Changing “by herself” to “by itself” in a diagnostic replay let it identify the jump key. A false key reading in the scenery and an unstable estimate of the fox's position still got in the way.

[Pearl Basin](fresh/discs-596.jpg) showed “Space to start”. The player read the key correctly and recognized it was first. The instruction to wait **after** placing a disc blocked it before it placed one.

[Ember Survey](fresh/field-596.jpg) accepted Enter. The caption changed to “Left-click to dig” and the player kept waiting for the start prompt to disappear. A separate check of the grid reader returned 11 by 9 cells for a 12 by 10 board.

In [Echo Reef](fresh/aim-596.jpg), the click on Play worked. Three red targets were moving. The player rejected the wording of both the scoring instruction and the penalty, so it never tried to aim.

## Who wrote the games

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across the fourteen rounds the 84 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 13](fresh/reference-replay.json) · [Replay revision 14](fresh/trial-replay.json)

## Same pictures, different instructions

I kept six opening pictures fixed and changed the instructions 48 times. Both revisions got the same 20 starts right and skipped the same four. One miss asked the player to accept the defaults with Enter. All three players waited on all 24 instructions that required it. I checked all 672 pairs of instructions across 14 rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 0 | 0 | 0 | 1 | 1 | 0 |
| [Revision 13](reference-openings.json) | 2 | 3 | 4 | 3 | 4 | 4 |
| [Revision 14](trial-openings.json) | 2 | 3 | 4 | 3 | 4 | 4 |

## Six rematches

Revision 13 scored twice across all six games. It never got a second point in the same game. Revision 14 scored in all six and got a second point in five. It beat revision 13 five times and tied once. It beat #389 in all six.

| Game | #389 | Revision 13 | Revision 14 |
| --- | --- | --- | --- |
| Quillrush | 0.45 / – / – / 0 | 0.45 / – / – / 0 | 0.45 / 2.75 / 6.65 / 2 |
| Parcel Pool | idle | 0.45 / – / – / 0 | 0.45 / 1.75 / 3.35 / 8 |
| Jelly Census | idle | idle | 0.55 / 1.15 / 1.75 / 8 |
| Solstice | – / – / – / 0 | idle | 0.45 / 1.25 / 2.85 / 6 |
| Ink & Pearl | 0.45 / – / – / 0 | 0.45 / 0.95 / – / 1 | 0.45 / 0.95 / 1.95 / 7 |
| Amber Basin | – / – / – / 0 | 0.45 / 1.15 / – / 1 | 0.45 / 1.15 / – / 1 |

The counters reached [21 deliveries](rematch/drag-596.jpg) and [61 photos](rematch/aim-596.jpg). I stopped counting at eight for the comparison. The sixth disc [won Solstice](rematch/columns-180.jpg). Then the player sat out the [next board](rematch/columns-596.jpg).

It cleared [two cacti](rematch/runner-596.jpg) and lost track of the ground for much of the run. In [Ink & Pearl](rematch/discs-596.jpg) it moved seven times, then stopped with legal moves still lit and a 3–15 deficit. The [minefield](rematch/field-596.jpg) gave it a single corner clue. It waited for a safe move it could prove.

[Rematch schedule](rematch/registration.json) · [Control runs](rematch/controls.json) · [Scores](rematch/results.json) · [Recordings](rematch/cameras/) · [Replay #389](rematch/ranked-replay.json) · [Replay revision 13](rematch/reference-replay.json) · [Replay revision 14](rematch/trial-replay.json)

## What changed

A reminder to jump can stay on screen after the start menu disappears. I now check whether the start key was delivered and the scene changed before I use that key to jump. For dragging and aiming I connect the instruction to the object on screen. On the disc board I check that the opponent made a legal reply before I move again.

A missed drag receipt initially broke the next game's start. I fixed that and reran the tests. In a separate timing check under parallel load, two replies took 217 and 204 ms against a 200 ms limit. I reran that check on its own. Its slowest reply took 40 ms. The slowest revision 14 reply in the six rematches took 57 ms.

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the thirteenth revision, rebuilt below. Run from this folder. The [patch](continue.patch) applies to the thirteenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,147,939 bytes. The offline upload measured 1,038,890 bytes, leaving 9,686 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 479 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The thirteen earlier prompt sets are development data. It got 298/312 correct starts on those and held back on all 312 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 13. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../crossed/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../crossed/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../crossed/prepare.py new ../.. ../crossed/build.json "$out/thirteenth"
python -I -B "$out/thirteenth/archive.py" unpack ../crossed/fresh/cameras "$out/thirteenth"
cp ../crossed/fresh/registration.json "$out/thirteenth/"
for test_name in board runner aim drag
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/thirteenth" "$out/continue-$test_name-tests.json"
    cmp "continue-$test_name-tests.json" "$out/continue-$test_name-tests.json"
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
        pin=20dd7202023f4476fa5f4947f9008b8f53291965b3a9951ab9f00e63a31745df
        folder=rematch
    else
        pin=2594fb3a3f7d2138a96226f01f91ad51886c001a32b183ab014cd13722aa1e4f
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
    cmp "../../../media/practice-demos/continued-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
