# One square left at 57 to 6

Revision 17 scored in four of six new games. That’s a first in this series. Revision 16 promptly did it too. They made the same 894 decisions and saw the same pictures. My target also required beating revision 16 on at least one game and losing none. I got six ties.

[Six unfamiliar games](../../../media/practice-demos/intent-play/fresh.mp4) · [Six rematches](../../../media/practice-demos/intent-play/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8189953711) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8190010471) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows start, first point and second point in seconds, followed by score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 16 | Revision 17 |
| --- | --- | --- | --- |
| Saltwind | 0.45 / – / – / 0 | 0.45 / 2.60 / 12.10 / 8 | 0.45 / 2.60 / 12.10 / 8 |
| Parcel Press | idle | idle | idle |
| Cloud Patrol | idle | 0.55 / – / – / 0 | 0.55 / – / – / 0 |
| Kiln Row | idle | 0.45 / 1.20 / 2.80 / 6 | 0.45 / 1.20 / 2.80 / 6 |
| Jade Court | 0.45 / – / – / 0 | 0.45 / 0.85 / 1.85 / 8 | 0.45 / 0.85 / 1.85 / 8 |
| Reef Survey | – / – / – / 0 | 0.45 / 1.05 / – / 1 | 0.45 / 1.05 / – / 1 |

Revision 17 started five games, took another action in four and scored twice or more in three. It beat my Kaggle submission #389 on four games, tied two and lost none. Its slowest decision took 77.707 ms of the 200 ms budget.

On Saltwind the counter showed [nine jumps cleared](fresh/runner-596.jpg). On Jade Court the last picture showed [57 black discs to six white](fresh/discs-596.jpg) with one square open. Kiln Row [reached round two](fresh/columns-596.jpg) and waited there. These are local practice games.

## Where the player stopped

In [Parcel Press](fresh/drag-596.jpg) the reader couldn’t quite decide between “Space” and “speed”. All three players spent 30 seconds looking at the start screen. I tried reading the key again in a slightly shorter box. That gave me the right first key. The player still needs to understand the sentence about both pieces moving after a delivery.

In [Cloud Patrol](fresh/aim-596.jpg) the player clicked Play, then watched the balloons drift past. It missed that the instructions describe a group of red targets and that hitting a green one counts as a miss. Supplying just that interpretation in a replay produced a click at 0.8 seconds. I stopped at the first different action.

[Reef Survey](fresh/field-596.jpg) opened six squares. The player thought all 80 were still covered. The dark gaps between tiles looked like raised edges. I checked all 80 faces in the opening picture and moved the cell boundaries into the gaps. That let the existing solver read the six clues. The two 1s in the second column have the same neighboring covered squares except for one extra square next to the lower 1. That extra square must be safe. At 1.4 seconds the replay picked it, row three, column three. The original attempt earned one point.

[Grid replay](probe_field.py) · [Before and after](field-probe.json)

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across seventeen rounds the 102 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 16](fresh/reference-replay.json) · [Replay revision 17](fresh/trial-replay.json)

## First moves under different wording

I gave each player the same six earlier opening pictures with 48 new sets of instructions. Half called for an immediate start. The others required waiting. Across 17 rounds I checked 816 pairs of instructions for duplicates after normalizing case, spacing and punctuation.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield | Started when told to wait |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 0 | 0 | 0 | 1/24 |
| [Revision 16](reference-openings.json) | 4 | 4 | 3 | 3 | 3 | 4 | 0/24 |
| [Revision 17](trial-openings.json) | 4 | 4 | 3 | 3 | 3 | 4 | 0/24 |

Both development players started correctly on 21 of 24 prompts. They missed the same three. [Prompts](prompts/)

## How many games start with the same instructions?

I gave each runner all 16 sets of runner instructions. I did the same for the delivery games. The player got one turn per combination. Then I checked whether a drag followed the Space press on the six recordings where the previous players had actually started. I stopped each replay at the first different input or 0.6 seconds, whichever came first.

| Recorded decisions | Revision 16 | Revision 17 |
| --- | ---: | ---: |
| Runner starts | 240/256 | 256/256 |
| Delivery starts | 190/256 | 227/256 |
| Accurate drags | 74/96 | 90/96 |
| Drags with a held key, failed start, wait instruction or reversed rule | 0/384 | 0/384 |

I checked both ends of each drag against a two-pixel allowance. The player kept every earlier correct drag and added 16 across four sets of instructions. The six misses were all on two screens. One put the key and the caption on opposite backgrounds. The other used widely spaced lettering.

[Start comparison](../contrast/probe_openings.py) · [Revision 16](../contrast/starts16.json) · [Revision 17](starts17.json) · [Drag comparison](transfer.py) · [Before](reference.json) · [After](transfer.json)

I changed three parts of the player.

- A word in the instructions can describe the work area. The player checks the action, source and destination together and looks for the key on screen. It can now follow a release command even if the next sentence explains what happens after the drop. [Launch tests](test_launch.py) · [Delivery tests](test_delivery.py)
- The runner measures letters again at higher contrast before treating a longer word as a competing key. It also accounts for a widening obstacle on its first approach. [Runner tests](test_runner.py)
- A hollow circle can have exactly the same color as a disc around its edge. I check the center against the board, then compare the indicated moves with the legal ones. The first version also accepted a board that blended into the pieces. An earlier test caught that. I restored the ambiguity check before interpreting the rings. [Disc tests](test_disc.py) · [Earlier grid test](../followup/test_grid.py)

## Six rematches

On Sunpass, the previous player saw two extra discs and waited. Revision 17 was [down 3–15 after 7.8 seconds](rematch/discs-156.jpg). It was [ahead 57–6 at 29.8 seconds](rematch/discs-596.jpg) with one square still open. Its first two legal moves took 0.95 and 1.95 seconds from the start of the clock.

The runner, delivery game and disc board each went from zero to eight verified points. The other three scores held. The slowest decision took 66.633 ms.

| Game | #389 | Revision 16 | Revision 17 |
| --- | --- | --- | --- |
| Sunset Relay | 0.45 / – / – / 0 | idle | 0.45 / 2.55 / 4.65 / 8 |
| Spool Drop | idle | idle | 0.45 / 1.75 / 3.15 / 8 |
| Lantern Tide | idle | 0.45 / 0.85 / 1.45 / 8 | 0.45 / 0.85 / 1.45 / 8 |
| Pier Four | idle | 0.45 / 1.20 / 2.70 / 6 | 0.45 / 1.20 / 2.70 / 6 |
| Sunpass | 0.45 / – / – / 0 | 0.45 / – / – / 0 | 0.45 / 0.95 / 1.95 / 8 |
| Drift Patrol | – / – / – / 0 | 0.45 / 1.15 / – / 1 | 0.45 / 1.15 / – / 1 |

[Rematch schedule](rematch/registration.json) · [Controls](rematch/controls.json) · [Scores](rematch/results.json) · [Cameras](rematch/cameras/) · [Replay #389](rematch/ranked-replay.json) · [Replay revision 16](rematch/reference-replay.json) · [Replay revision 17](rematch/trial-replay.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the sixteenth revision, rebuilt below. Run from this folder. The [patch](intent.patch) applies to the sixteenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,153,442 bytes. The offline upload measured 1,045,793 bytes, leaving 2,783 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 584 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The sixteen earlier prompt sets are development data. It got 356/384 correct starts on those and held back on all 384 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 16. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../contrast/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../contrast/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../ground/restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../ground/prepare.py new ../.. ../ground/build.json "$out/fifteenth"
python -I -B "$out/fifteenth/archive.py" unpack ../ground/fresh/cameras "$out/fifteenth"
cp ../ground/fresh/registration.json "$out/fifteenth/"
python -I -B ../contrast/prepare.py new ../.. ../contrast/build.json "$out/sixteenth"
python -I -B "$out/sixteenth/archive.py" unpack ../contrast/fresh/cameras "$out/sixteenth"
cp ../contrast/fresh/registration.json "$out/sixteenth/"
for test_name in delivery runner launch disc
do
    sample="$out/sixteenth"
    if [ "$test_name" = delivery ]
    then
        sample="$out/fifteenth"
    fi
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$sample" "$out/intent-$test_name-tests.json"
    cmp "intent-$test_name-tests.json" "$out/intent-$test_name-tests.json"
done
python -I -B transfer.py "$out/reference/modules" "$KIT" .. "$out/reference.json"
cmp reference.json "$out/reference.json"
python -I -B transfer.py "$out/current/modules" "$KIT" .. "$out/transfer.json" --previous "$out/reference.json"
cmp transfer.json "$out/transfer.json"
python -I -B ../contrast/probe_openings.py "$out/current/modules" "$KIT" > "$out/starts17.json"
cmp starts17.json "$out/starts17.json"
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
        pin=3ed6be339c29e2465b67e11af248b1fb5220a47c2f00a6bcd21ea98b6dfd0a0e
        folder=rematch
    else
        pin=808658ed2a7e43e4d49041dfd7d3827ea890cc18fe9f7e2863c99e4785b18d9e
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
    cmp "../../../media/practice-demos/intent-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B probe_field.py "$out/current/modules" "$KIT" "$out/new" > "$out/field-probe.json"
cmp field-probe.json "$out/field-probe.json"
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
