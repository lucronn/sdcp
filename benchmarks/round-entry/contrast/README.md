# Six rematches and two stubborn start screens

Revision 16 scored in all six rematches and three of six new games. On the new games it made the same 894 decisions as revision 15. I wanted four scoring games, at least one improvement and no losses. Three ties at zero turned out to be an effective way of missing that target.

[Six unfamiliar games](../../../media/practice-demos/contrast-play/fresh.mp4) · [Six rematches](../../../media/practice-demos/contrast-play/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8189143977) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8189198073) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows start, first point and second point in seconds, followed by score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 15 | Revision 16 |
| --- | --- | --- | --- |
| Sunset Relay | 0.45 / – / – / 0 | idle | idle |
| Spool Drop | idle | idle | idle |
| Lantern Tide | idle | 0.45 / 0.85 / 1.45 / 8 | 0.45 / 0.85 / 1.45 / 8 |
| Pier Four | idle | 0.45 / 1.20 / 2.70 / 6 | 0.45 / 1.20 / 2.70 / 6 |
| Sunpass | 0.45 / – / – / 0 | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Drift Patrol | – / – / – / 0 | 0.45 / 1.15 / – / 1 | 0.45 / 1.15 / – / 1 |

Revision 16 started four games and took another action in three. It scored twice or more in two. The slowest decision took 71.621 ms of the 200 ms budget. Compared with Kaggle entry #389 it won three comparisons, tied three and lost none.

Lantern Tide recorded [29 hits in a row](fresh/aim-596.jpg). The first two landed 0.85 and 1.45 seconds in. In Pier Four the sixth placement [completed four along the bottom](fresh/columns-188.jpg). The next round [sat empty](fresh/columns-596.jpg). Drift Patrol [revealed one square](fresh/field-596.jpg). The player read the 1 and had no guaranteed safe move.

## Why two games never started

I took 16 opening screens and 16 sets of instructions for each type of game. I kept the screen fixed and changed only the controls and description. Each cell in the data records a fresh player's first decision. I ran this after scoring. A Space press says the player tried to start. The game has to run to tell me whether it worked.

| First decision | Sunset Relay and earlier runners | Spool Drop and earlier delivery games |
| --- | ---: | ---: |
| Revision 15, all combinations | 210/256 | 190/256 |
| Revision 16, all combinations | 240/256 | 190/256 |
| Revision 16, new screen with older instructions | 0/15 | 12/15 |
| Revision 16, older screens with new instructions | 15/15 | 0/15 |

On [Sunset Relay](fresh/runner-596.jpg) the text reader saw a second key, Enter, in the word “crates”. Checking for extra letters around that match let it press Space. On [Spool Drop](fresh/drag-596.jpg) I changed “open the sewing table” to “start” and got Space on the same picture. The next tests need to distinguish printed key names from pieces of ordinary words and recognize launch instructions with unfamiliar nouns.

[Screen cross-check](probe_openings.py) · [Revision 15](starts15.json) · [Revision 16](starts16.json)

[Sunpass](fresh/discs-596.jpg) started and then stalled. The board reader counted two hollow move markers as pieces, giving it six discs where there were four. In a separate check on frame 12, checking the centers of the rings against the board and matching the legal moves produced a legal D3 click. These three checks cover one decision each. The scores above come from the original frozen players.

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across sixteen rounds the 96 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 15](fresh/reference-replay.json) · [Replay revision 16](fresh/trial-replay.json)

## First moves under different wording

I also kept six older start screens fixed and changed the instructions. Both new revisions chose the correct first action on 20 of 24 positive prompts. All three players waited on all 24 prompts that required waiting. I checked the wording of 768 instruction pairs across 16 rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 2 | 0 | 0 |
| [Revision 15](reference-openings.json) | 3 | 4 | 3 | 2 | 4 | 4 |
| [Revision 16](trial-openings.json) | 3 | 4 | 3 | 2 | 4 | 4 |

## What changed

I crossed the original 15 sets of delivery instructions with six recorded openings. Those were the six where the player pressed Space and waited for release. Each replay ends at the first different input or 0.6 seconds. Both ends of a drag have to land within two pixels of the scripted control.

| On the same recordings | Revision 15 | Revision 16 |
| --- | ---: | ---: |
| Accurate drags out of 90 | 57 | 74 |
| Drags that should have been withheld out of 360 | 0 | 0 |
| Covered boards found at the first control click out of 15 | 14 | 15 |

The player kept all 57 earlier drags. The 17 gains span 12 sets of instructions. It can now follow a command that names the same ball twice with slightly different wording. When the background shares the target color, it looks for a distinct bright object and checks for other plausible destinations. I repeated each test with the key held, the start rejected, a wait instruction and a reversed scoring rule.

A full-width header had hidden the horizontal edges of a smaller board from the grid reader. Searching between the columns it had already found recovered the rows. I also checked that covered tiles look alike. Otherwise the player picked up five extra pictures of disc boards. I checked 270 frames including repeated screens. The two extra detections both came from the same minefield.

[Previous results](reference.json) · [New results](transfer.json) · [Replay test](transfer.py) · [Instructions](test_roles.py) · [Color conflicts](test_vision.py) · [Grid checks](test_grid.py) · [Runner checks](test_runner.py)

## Six rematches

I went back to the [previous six games](../ground/README.md). Revision 16 scored on all six, beating revision 15 on three and tying the rest. Its slowest decision took 68.401 ms. Five games reached the eight-point cap. In Ochre Dig the first square [revealed a 1](rematch/field-596.jpg). The player kept waiting for the square to open.

I replayed all 149 decisions. The tile center brightened from 176 to 239 on a scale of 0 to 255. The border still looked raised, so the player treated it as covered. When I sent the inside of the tile directly to the digit reader, it read 1. Even with that correction the lone clue gave no guaranteed safe move. [Replay code](probe_field.py) · [Tile readings](field-probe.json)

| Game | #389 | Revision 15 | Revision 16 |
| --- | --- | --- | --- |
| Dusty Paces | 0.45 / – / – / 0 | idle | 0.45 / 2.65 / 4.95 / 8 |
| Tidal Relay | idle | 0.45 / – / – / 0 | 0.45 / 1.65 / 3.05 / 8 |
| Reef Patrol | idle | 0.50 / 1.10 / 1.50 / 8 | 0.50 / 1.10 / 1.50 / 8 |
| Amber Arcade | 0.40 / 1.25 / 3.05 / 8 | 0.40 / 1.25 / 3.05 / 8 | 0.40 / 1.25 / 3.05 / 8 |
| Tideglass | 0.45 / – / – / 0 | 0.45 / 0.95 / 2.15 / 8 | 0.45 / 0.95 / 2.15 / 8 |
| Ochre Dig | 0.45 / – / – / 0 | 0.45 / – / – / 0 | 0.45 / 1.15 / – / 1 |

I checked the counters after the cap. The runner [cleared 11 tanks](rematch/runner-596.jpg), the delivery player [moved 22 balls](rematch/drag-596.jpg) and the aiming player [hit 45 targets in a row](rematch/aim-596.jpg). In Tideglass it [stopped on its turn](rematch/discs-596.jpg), down 25 to 5. The test counts a legal placement even when the player goes on to lose ground.

[Rematch schedule](rematch/registration.json) · [Controls](rematch/controls.json) · [Scores](rematch/results.json) · [Cameras](rematch/cameras/) · [Replay #389](rematch/ranked-replay.json) · [Replay revision 15](rematch/reference-replay.json) · [Replay revision 16](rematch/trial-replay.json)

## What the first build broke

The stricter parser rejected a short mouse label and the color search could pick the wrong square if a large background hid the other one. I corrected both and repeated the checks. I also fixed a comparison in the grid test so identical coordinates survive the trip through JSON.

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the fifteenth revision, rebuilt below. Run from this folder. The [patch](contrast.patch) applies to the fifteenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,150,832 bytes. The offline upload measured 1,043,487 bytes, leaving 5,089 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 551 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The fifteen earlier prompt sets are development data. It got 336/360 correct starts on those and held back on all 360 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 15. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../ground/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../ground/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../ground/restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../ground/prepare.py new ../.. ../ground/build.json "$out/fifteenth"
python -I -B "$out/fifteenth/archive.py" unpack ../ground/fresh/cameras "$out/fifteenth"
cp ../ground/fresh/registration.json "$out/fifteenth/"
for test_name in runner roles grid vision
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/fifteenth" "$out/contrast-$test_name-tests.json"
    cmp "contrast-$test_name-tests.json" "$out/contrast-$test_name-tests.json"
done
python -I -B transfer.py "$out/reference/modules" "$KIT" .. "$out/reference.json"
cmp reference.json "$out/reference.json"
python -I -B transfer.py "$out/current/modules" "$KIT" .. "$out/transfer.json" --previous "$out/reference.json"
cmp transfer.json "$out/transfer.json"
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
        pin=1c5b71b70a42786bc9efac1bc90bb462bc062f3551daa34679a220a27fade2c4
        folder=rematch
    else
        pin=2a07b9c2359aa358e9d8ea4c593365f2b7466aec4d61e1c17ff13e1e8a248ca2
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
    cmp "../../../media/practice-demos/contrast-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B probe_field.py "$out/current/modules" "$KIT" "$out/rematch" > "$out/field-probe.json"
cmp field-probe.json "$out/field-probe.json"
python -I -B probe_openings.py "$out/reference/modules" "$KIT" > "$out/starts15.json"
cmp starts15.json "$out/starts15.json"
python -I -B probe_openings.py "$out/current/modules" "$KIT" > "$out/starts16.json"
cmp starts16.json "$out/starts16.json"
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
