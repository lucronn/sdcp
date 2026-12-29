# Three scores and 894 identical decisions

Revision 15 scored twice in all six rematches within five seconds. On six unfamiliar games it made exactly the same 894 decisions as revision 14. Both scored in three games. I needed four and at least one win over revision 14 with no losses.

[Six unfamiliar games](../../../media/practice-demos/grounded-play/fresh.mp4) · [Six rematches](../../../media/practice-demos/grounded-play/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8188378511) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8188446059) · [Combined result](summary.json)

## First attempts

Each player got 30 seconds per game. The table shows start, first point and second point in seconds, followed by score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight outcomes per game, each confirmed on screen after a separate action. The higher count wins the comparison. In a board game, a legal move earns a point.

| Game | #389 | Revision 14 | Revision 15 |
| --- | --- | --- | --- |
| Dusty Paces | 0.45 / – / – / 0 | idle | idle |
| Tidal Relay | idle | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Reef Patrol | idle | 0.50 / 1.10 / 1.50 / 8 | 0.50 / 1.10 / 1.50 / 8 |
| Amber Arcade | 0.40 / 1.25 / 3.05 / 8 | 0.40 / 1.25 / 3.05 / 8 | 0.40 / 1.25 / 3.05 / 8 |
| Tideglass | 0.45 / – / – / 0 | 0.45 / 0.95 / 2.15 / 8 | 0.45 / 0.95 / 2.15 / 8 |
| Ochre Dig | 0.45 / – / – / 0 | 0.45 / – / – / 0 | 0.45 / – / – / 0 |

Both revisions started five games and made another move in three. Each scored a second point in those three by 3.05 seconds. My Kaggle entry #389 started four and scored in one. Revision 15 beat it in Reef Patrol and Tideglass and tied the other four. Its slowest decision took 78.889 ms against a 200 ms limit.

I checked the screens after the eight-point cap. Reef Patrol shows [45 hits in a row](fresh/aim-596.jpg). In Amber Arcade the 14th placement [won the round](fresh/columns-500.jpg). The next board [stayed empty](fresh/columns-596.jpg). In Tideglass the player stopped on its turn, [down 25 to 5](fresh/discs-596.jpg). All three scored eight. One clearly enjoyed the scoring system.

## Where it stopped

**Ochre Dig.** A [full-width header](fresh/field-596.jpg) set the cutoff for detecting horizontal edges at 352 pixels. Most rows fell just short. I reran the search between the two outer columns the player had already found. It recovered all 110 squares and clicked the first one at 0.8 seconds. I stopped the replay at that click.

[Grid test](probe_grid.py) · [Original and changed decisions](grid-probe.json)

**Tidal Relay.** The [blue background](fresh/drag-596.jpg) confused the search for a blue square. Filtering out darker pixels found both objects. The player still skipped. I also had to remove the first sentence of the goal while keeping the controls and scoring rule. Only then did it drag from the ball to the square. Both tests end at the first changed input. The original scores stay at zero.

[Controlled replay](probe_delivery.py) · [Four decisions](probe.json)

**Dusty Paces.** The player rejected the launch wording in the [controls](independent/games/runner.json). It also read an Enter prompt in the subtitle on a [screen asking for Space](fresh/runner-596.jpg). It waited all 149 turns.

Three independent agents each wrote two games and 16 instructions after I froze the notebooks. I verified that a scripted control could start and score in each game and published the hashes, seeds and play order. I rotated the players through all six orders. Across the fifteen rounds the 90 games have distinct HTML and distinct pairs of instructions. They use the same six kinds of controls.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 14](fresh/reference-replay.json) · [Replay revision 15](fresh/trial-replay.json)

## Same six pictures, 48 new instructions

I changed the wording while keeping the original six start screens. Both revisions got the same 18 starts right. Each missed six, including two versions of the instructions for the column game. All three players waited on all 24 prompts that required it. I checked the 720 pairs of instructions from 15 rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 2 | 0 | 0 | 0 | 2 | 1 |
| [Revision 14](reference-openings.json) | 3 | 3 | 3 | 2 | 3 | 4 |
| [Revision 15](trial-openings.json) | 3 | 3 | 3 | 2 | 3 | 4 |

## One instruction kept the ball still

I took two games where the controls said to drag a red ball to a blue square. I switched the goal, the control text and the screen independently. Each player saw eight combinations with the same first two actions, Space and a wait for release.

| Goal | Instructions | Parcel Pool screen | Garnet Dispatch screen |
| --- | --- | --- | --- |
| Parcel Pool | Parcel Pool | Both dragged | Both dragged |
| Parcel Pool | Garnet Dispatch | Both dragged | Both dragged |
| Garnet Dispatch | Parcel Pool | Only 15 dragged | Only 15 dragged |
| Garnet Dispatch | Garnet Dispatch | Only 15 dragged | Only 15 dragged |

Revision 14 found both objects but skipped every time the goal described the scoring rule and how to find the next pair. Revision 15 keeps those consequences separate from the current command. It chose the right endpoints in all eight cases. I stopped at the first different action, 0.6 seconds in. The rematches below measure whether the delivery finished.

[Previous decisions](baseline-drag.json) · [New decisions](ground-drag-tests.json) · [Test](test_drag.py) · [Old goal](../crossed/independent/games/drag.json) · [New goal](../continue/independent/games/drag.json)

## Rematches

Revision 15 scored a second point in every game within five seconds. Neither earlier player scored in any of these six. Each player had the same 30 seconds and the same eight-point cap.

| Game | #389 | Revision 14 | Revision 15 |
| --- | --- | --- | --- |
| Bramble Dash | idle | 0.45 / – / – / 0 | 0.45 / 2.85 / 4.95 / 8 |
| Garnet Dispatch | idle | 0.45 / – / – / 0 | 0.45 / 1.65 / 3.00 / 8 |
| Echo Reef | idle | 0.55 / – / – / 0 | 0.55 / 1.15 / 1.55 / 8 |
| Sunset Stacks | idle | idle | 0.45 / 1.30 / 2.80 / 6 |
| Pearl Basin | 0.45 / – / – / 0 | idle | 0.45 / 0.95 / 2.35 / 8 |
| Ember Survey | – / – / – / 0 | 0.45 / – / – / 0 | 0.45 / 1.15 / 2.15 / 8 |

The on-screen counters went further. The runner [cleared 12 stumps](rematch/runner-596.jpg), the delivery player [moved 23 parcels](rematch/drag-596.jpg) and the aiming player [hit 61 targets](rematch/aim-596.jpg). The grid reader found 120 squares in [Ember Survey](rematch/field-596.jpg). The display said 37 safe tiles were left.

Six drops [won the first round](rematch/columns-184.jpg) of Sunset Stacks. The player then [sat out the second](rematch/columns-596.jpg). In [Pearl Basin](rematch/discs-596.jpg) it stopped on its own turn with legal moves visible and the opponent ahead 25 to 1. Giving a point for a legal placement measures activity. It can reward a player that is losing badly.

[Rematch schedule](rematch/registration.json) · [Control runs](rematch/controls.json) · [Scores](rematch/results.json) · [Recordings](rematch/cameras/) · [Replay #389](rematch/ranked-replay.json) · [Replay revision 14](rematch/reference-replay.json) · [Replay revision 15](rematch/trial-replay.json)

## Checks that caught regressions

A runner fix broke detection of a landing. Another version lost the next obstacle while a jump was queued. I kept the motion tracker running while the key is held. The grid reader also mistook raised edges for gaps between squares. Checking the outer edges restored the missing clicks. I recovered the 480 recorded decisions across the 12 affected traces.

One board test took 214 ms when I ran several checks in parallel. The limit is 200 ms. I repeated the same check with fewer competing jobs and the slowest of its 248 decisions took 39 ms. Revision 15 took at most 55.195 ms in the rematches.

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the fourteenth revision, rebuilt below. Run from this folder. The [patch](ground.patch) applies to the fourteenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,145,011 bytes. The offline upload measured 1,038,282 bytes, leaving 10,294 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 521 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The fourteen earlier prompt sets are development data. It got 318/336 correct starts on those and held back on all 336 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 14. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../continue/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../continue/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../continue/prepare.py new ../.. ../continue/build.json "$out/fourteenth"
python -I -B "$out/fourteenth/archive.py" unpack ../continue/fresh/cameras "$out/fourteenth"
cp ../continue/fresh/registration.json "$out/fourteenth/"
for test_name in board runner aim
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/fourteenth" "$out/ground-$test_name-tests.json"
    cmp "ground-$test_name-tests.json" "$out/ground-$test_name-tests.json"
done
python -I -B ../continue/prepare.py rematch ../.. ../continue/build.json "$out/delivery"
python -I -B "$out/delivery/archive.py" unpack ../continue/rematch/cameras "$out/delivery"
python -I -B test_drag.py "$out/reference/modules" "$KIT" "$out/fourteenth" "$out/baseline-drag.json" "$out/delivery" --baseline
cmp baseline-drag.json "$out/baseline-drag.json"
python -I -B test_drag.py "$out/current/modules" "$KIT" "$out/fourteenth" "$out/ground-drag-tests.json" "$out/delivery"
cmp ground-drag-tests.json "$out/ground-drag-tests.json"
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
        pin=bd92488841bb24d88828d921b2cfccf6e63a0df9f62044ab34ac8c57b41ad378
        folder=rematch
    else
        pin=0e9e287cd4f71be896f914fbd5e3a60e6bee3525438453055af8989c7554c4e3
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
    cmp "../../../media/practice-demos/grounded-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B probe_delivery.py "$out/current/modules" "$KIT" "$out/new" > "$out/probe.json"
cmp probe.json "$out/probe.json"
python -I -B probe_grid.py "$out/current/modules" "$KIT" "$out/new" > "$out/grid-probe.json"
cmp grid-probe.json "$out/grid-probe.json"
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
