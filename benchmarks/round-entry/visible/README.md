# Six rematches and a missed jump

SDCP cleared two crates in a game I used to fix its jumps. In a new game it mistook the horizon for the ground. The rocks did fine.

Revision 9 scored in **six of six rematches** and **two of six unfamiliar games**. It tied revision 8 (#398) in all six new games. I had set a target of at least four scoring games, one win over revision 8 and zero losses. The first two targets are still open.

[Six unfamiliar games](../../../media/practice-demos/visible-controls-rematch/fresh.mp4) · [Six rematches](../../../media/practice-demos/visible-controls-rematch/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8183171809) · [Game registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8183218722) · [Combined result](summary.json)

## First attempts

Each player got one 30-second run per game. The table shows the start and first point in seconds, then the score. A dash means the event never happened. Idle means all 149 turns were skips. I counted up to eight visible successes per game after launch.

| Game | #389 | #398 | Revision 9 |
| --- | --- | --- | --- |
| Salt Sprint | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Pearl Port | idle | idle | idle |
| Buoy Bloom | idle | 0.55 / – / 0 | 0.55 / – / 0 |
| Orbit Four | – / – / 0 | 0.45 / 1.20 / 6 | 0.45 / 1.20 / 6 |
| Amber Grove | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Sounding Bay | – / – / 0 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

Revision 9 beat my Kaggle entry (#389) in two local games and tied it in four. It placed six discs and [won the first match](fresh/columns-596.jpg) in Orbit Four. It opened [one safe area](fresh/field-596.jpg) in Sounding Bay. The other four games ended at zero.

- [Salt Sprint](fresh/runner-596.jpg) started. The track detector chose a horizontal line 29 pixels above the runner’s feet in the reduced image. The player never jumped.
- [Pearl Port](fresh/drag-596.jpg) displayed Space. All three players spent 30 seconds looking at it. Revision 9 missed the key label.
- [Buoy Bloom](fresh/aim-596.jpg) got one click on Play. The player couldn’t parse the target instructions, so it skipped the next 148 turns.
- [Amber Grove](fresh/discs-596.jpg) opened with four legal moves. The board reader rejected the rightmost column. The score stayed 2–2, with zero captures.

I checked the camera pictures through the first difference in actions. All 18 first attempts passed the recording checks. I verified 10,728 frames and 2,664 input receipts, then replayed all 2,682 decisions. The slowest reply took 62.541 ms against a 200 ms limit.

Three agents each wrote two games after I froze the player. I checked that a separate control could start and score in each, then registered the games, seeds and play order. I rotated the three players through all six play orders and ran different games in parallel. Across nine rounds, all 54 HTML files and all 54 pairs of game instructions were distinct.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #398](fresh/reference-replay.json) · [Replay revision 9](fresh/trial-replay.json)

## Same pictures, different instructions

I changed the wording on fixed opening pictures. Revision 9 started **19 of 24** times when asked. It picked up one more instruction that used Space for both starting and jumping. All three players waited in all 24 cases that called for waiting. I checked all 432 instruction pairs across the nine rounds for duplicates.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 1 | 1 | 1 |
| [#398](reference-openings.json) | 2 | 2 | 3 | 3 | 4 | 4 |
| [Revision 9](trial-openings.json) | 3 | 2 | 3 | 3 | 4 | 4 |

## Six rematches

I used [the previous six games](../readout/) to find the bugs. I kept the original recordings for #389 and #398. Revision 9 scored in all six games. It won three and tied three against revision 8. It won five and tied one against #389.

| Game | #389 | #398 | Revision 9 |
| --- | --- | --- | --- |
| Dune Courier | idle | idle | 0.45 / 2.65 / 2 |
| Berry Post | idle | idle | 0.45 / 1.75 / 8 |
| Penny Pop | idle | 0.55 / 3.15 / 8 | 0.55 / 3.15 / 8 |
| Tide Four | – / – / 0 | 0.45 / 1.25 / 6 | 0.45 / 1.25 / 6 |
| Tide & Ink | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 0.95 / 8 |
| Amber Quarry | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

- In Dune Courier the player used Space to start, then used it again to [clear two crates](rematch/runner-596.jpg). An early change cropped out the top of a taller character in an older game. I made the search area taller and repeated the [jump tests](test_jump.py).
- In Berry Post the player picked the ball out from the stripes, checked where to release it and [completed 22 deliveries](rematch/drag-596.jpg). [Drop tests](test_drop.py)
- In Tide & Ink the player read the hollow rings as legal moves. It made its first capture at 0.95 seconds and [led 57 to 6 at the buzzer](rematch/discs-596.jpg). [Disc tests](test_disc.py)

[Rematch scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Decision replay](rematch/trial-replay.json) · [Video receipts for first attempts](fresh.json) and [rematches](rematch.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the eighth revision, rebuilt below. Run from this folder. The [patch](visible.patch) applies to the eighth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,150,462 bytes. The offline upload measured 1,030,133 bytes, leaving 18,443 bytes below the limit. [Serialization receipt](serialization.json)

The player passed 1,112 installed tests, 230 regressions and 291 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The eight earlier prompt sets are development data. It got 184/192 correct starts on those and held back on all 192 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and #398. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../readout/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../readout/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../readout/prepare.py new ../.. ../readout/build.json "$out/eighth"
python -I -B "$out/eighth/archive.py" unpack ../readout/fresh/cameras "$out/eighth"
for test_name in jump drop disc
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/eighth" "$out/visible-$test_name-tests.json"
    cmp "visible-$test_name-tests.json" "$out/visible-$test_name-tests.json"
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
        pin=86f4c009c50da25ea53afe1f3891eb8f16cec4f44d17c3706c30b36f3beba4e8
        folder=rematch
    else
        pin=56944541119c12f09c832945bbed5f96aca6b9e092db0668a2a740dea5502536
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
    cmp "../../../media/practice-demos/visible-controls-rematch/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
)
```
