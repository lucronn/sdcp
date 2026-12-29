# One word stopped a delivery

SDCP could see the red ball and the blue square. I asked it to send the ball over. It spent 30 seconds considering the matter. Changing “Send” to “Move” in a replay got the drag on the third turn.

Revision 10 scored in **six of six rematches** and **two of six new games**. I wanted points in at least four new games, one win over revision 9 and zero losses. It tied revision 9 in all six. Against my Kaggle entry (#389) it won two and tied four in local play.

[Six unfamiliar games](../../../media/practice-demos/play-recovery/fresh.mp4) · [Six rematches](../../../media/practice-demos/play-recovery/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8183983739) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8184032607) · [Combined result](summary.json)

## First attempts

Each player had 30 seconds per game. The table shows the start and first point in seconds, then the score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight successful actions per game after launch.

| Game | #389 | Revision 9 | Revision 10 |
| --- | --- | --- | --- |
| Dusk Express | idle | 0.45 / 2.70 / 8 | 0.45 / 2.70 / 8 |
| Sorting Office | idle | 0.45 / – / 0 | 0.45 / – / 0 |
| Ember Tide | idle | 0.55 / – / 0 | 0.55 / – / 0 |
| Kiln Four | – / – / 0 | – / – / 0 | – / – / 0 |
| Sable Sound | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Basalt Watch | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- [Dusk Express](fresh/runner-596.jpg) finished at 289 meters with 11 crates cleared. Revision 9 also reached the eight-point limit.
- [Basalt Watch](fresh/field-596.jpg) opened one safe square in the top left. The clue said one of its three neighbors held a mine.
- [Sorting Office](fresh/drag-596.jpg) started and sat still. The player had located the ball and square to within two pixels. I replayed the first four decisions and changed only “Send” to “Move”. It chose the correct drag on turn three.
- [Sable Sound](fresh/discs-596.jpg) showed four legal moves. The player read all four discs correctly but couldn’t tell which color it was playing. In replay, changing “You move first as black” to “You play black first” produced a click on the top gold dot.
- [Kiln Four](fresh/columns-596.jpg) showed “Enter to start”. SDCP clicked the bottom of the middle column instead. The opening picture stayed on screen for all 149 turns.
- [Ember Tide](fresh/aim-596.jpg) got one click on Play and none on the lanterns. In replay, a simpler description of the moving red targets and the green ones to avoid produced an aimed click on turn four.

I used the wording changes only to diagnose the misses after recording the games. I kept every original score.

Revisions 9 and 10 saw identical pictures in all 3,576 frames. They made the same choices on 881 of 894 turns. On the other 13 turns the new runner held Space for 100 ms instead of 400 ms. The jumps landed in exactly the same places.

All 18 first attempts passed the recording checks. I verified the common opening pictures, 10,728 frames and 2,664 input receipts, then replayed all 2,682 decisions. The slowest reply took 73.765 ms against a 200 ms limit.

Three agents each wrote two games after I froze the player. I checked that a scripted control could score in each game, registered the six seeds and used each possible player order once. The 60 games in the ten rounds have distinct HTML and distinct pairs of instructions. They cover the same six kinds of games.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay revision 9](fresh/reference-replay.json) · [Replay revision 10](fresh/trial-replay.json)

## Same pictures, different instructions

I kept the opening pictures fixed and changed the wording. Revisions 9 and 10 made the same four mistakes. Both started correctly in **20 of 24** cases. My Kaggle entry managed **3 of 24**. All three waited in all 24 cases that called for waiting. I checked all 480 instruction pairs across ten rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 0 | 1 | 1 |
| [Revision 9](reference-openings.json) | 3 | 3 | 4 | 3 | 4 | 3 |
| [Revision 10](trial-openings.json) | 3 | 3 | 4 | 3 | 4 | 3 |

## Six rematches

I used [the earlier recordings](../visible/) to find the bugs and kept the original runs for #389 and revision 9. Revision 10 scored in all six games. It won four and tied two against revision 9. It won six against #389.

| Game | #389 | Revision 9 | Revision 10 |
| --- | --- | --- | --- |
| Salt Sprint | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.45 / 8 |
| Pearl Port | idle | idle | 0.45 / 1.80 / 8 |
| Buoy Bloom | idle | 0.55 / – / 0 | 0.55 / 1.15 / 8 |
| Orbit Four | – / – / 0 | 0.45 / 1.20 / 6 | 0.45 / 1.20 / 6 |
| Amber Grove | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 0.95 / 8 |
| Sounding Bay | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- In [Salt Sprint](rematch/runner-596.jpg) the player checked which horizontal line the rocks actually rolled along. It cleared 13. An earlier fix made it jump a frame too early in another game, so I limited the timing change to the lower track. [Jump tests](test_track.py)
- In [Pearl Port](rematch/drag-596.jpg) it read the Space key beside a caption, started and made 22 deliveries. [Delivery tests](test_delivery.py)
- In [Buoy Bloom](rematch/aim-596.jpg) it kept track of which color to hit when the instructions changed the word for the target. It hit 72 moving targets in 73 shots. [Aiming tests](test_group.py)
- In [Amber Grove](rematch/discs-596.jpg) it stopped after five moves because the reader was one pixel off. I fitted the grid to its seven interior lines. That got it to 32 confirmed moves and a 57–6 lead. The last click reached the game. The last picture still showed one empty square, so I left that click out. [Board tests](test_border.py)

The game counters keep going after the comparison reaches its limit of eight. I checked each move in Amber Grove by looking for the new black disc and at least one white disc that turned black between the click and the picture eight frames later. I counted 80 flips across the 32 moves.

[Rematch scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Replay](rematch/trial-replay.json) · [Film receipt](rematch.json) · [First attempt film receipt](fresh.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the ninth revision, rebuilt below. Run from this folder. The [patch](recovery.patch) applies to the ninth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,156,627 bytes. The offline upload measured 1,035,618 bytes, leaving 12,958 bytes below the limit. [Serialization receipt](serialization.json)

The player passed 1,112 installed tests, 230 regressions and 323 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The nine earlier prompt sets are development data. It got 203/216 correct starts on those and held back on all 216 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 9. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../visible/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../visible/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../visible/prepare.py new ../.. ../visible/build.json "$out/ninth"
python -I -B "$out/ninth/archive.py" unpack ../visible/fresh/cameras "$out/ninth"
for test_name in group track delivery border
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/ninth" "$out/recovery-$test_name-tests.json"
    cmp "recovery-$test_name-tests.json" "$out/recovery-$test_name-tests.json"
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
        pin=f542ae1a67514ba046266b165fc566f568d2dd7f9894caf69f77b217f0e1374a
        folder=rematch
    else
        pin=4b2f1186e3e5907b20d9de95aa4a572c50f4980b4e2b5a82e6c31a53c3e5fe0a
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
    cmp "../../../media/practice-demos/play-recovery/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
