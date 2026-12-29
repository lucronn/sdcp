# Nineteen hits and two missed starts

SDCP hit [19 moving targets without a miss](fresh/aim-596.jpg). It also spent a full minute waiting on two screens that said Space.

This is the first time one frozen player met both targets. It followed **22 of 24** new start instructions and made **zero false starts**. It scored in **three of six** unfamiliar games. Both #389, my Kaggle entry, and #397, my previous reference player, scored in one. This is a local practice test.

[Six unfamiliar games](../../../media/practice-demos/play-the-round/fresh.mp4) · [Six rematches](../../../media/practice-demos/play-the-round/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8182418001) · [Game registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8182467418) · [Combined result](summary.json)

## First attempts

Each cell shows the start time and first point in seconds, followed by the score. A dash means the event never happened. Idle means the player skipped all 149 turns. I counted up to eight verified gameplay actions per game after launch.

| Game | #389 | #397 | Revision 8 |
| --- | --- | --- | --- |
| Dune Courier | idle | idle | idle |
| Berry Post | idle | idle | idle |
| Penny Pop | idle | idle | 0.55 / 3.15 / 8 |
| Tide Four | – / – / 0 | – / – / 0 | 0.45 / 1.25 / 6 |
| Tide & Ink | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Amber Quarry | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

I needed points in at least three games, two wins over #397 and zero losses. Revision 8 beat #397 in Penny Pop and Tide Four, tied four games and lost none. It had the same two wins and four ties against #389.

- In Penny Pop the counter reached 19 hits and zero misses. The comparison stops counting at eight. SDCP placed six discs and [won the first match](fresh/columns-596.jpg) in Tide Four.
- All three players revealed [one safe area](fresh/field-596.jpg) in Amber Quarry. They all got into [Tide & Ink](fresh/discs-596.jpg) and left the four starting discs exactly where they found them.
- All three sat out [Dune Courier](fresh/runner-596.jpg) and [Berry Post](fresh/drag-596.jpg). Both asked for Space.

Three separate agents each wrote two games after the freeze. I checked all six games with separate controls before registration. The 48 game files and their instruction pairs across eight rounds were distinct. I rotated player order through all six permutations. Every player had one 30-second run per game. Different games ran in parallel.

The camera views matched up to the first different action. All 18 first attempts passed the recording checks. I verified 10,728 camera frames and 2,664 input receipts and reproduced all 2,682 decisions. The slowest response in the games took 66.917 ms against a 200 ms limit.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay revision 8](fresh/trial-replay.json)

## New instructions

The opening test keeps the pictures fixed and varies the instructions. I needed at least 18 correct starts and zero inputs on 24 instructions that called for waiting. All three players waited on all 24. I checked that the 384 instruction pairs used across the eight tests were distinct.

| Correct starts out of four | Run | Drag | Aim | Columns | Discs | Minefield |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [#389](ranked-openings.json) | 1 | 0 | 0 | 1 | 1 | 0 |
| [#397](reference-openings.json) | 1 | 0 | 0 | 1 | 1 | 0 |
| [Revision 8](trial-openings.json) | 2 | 4 | 4 | 4 | 4 | 4 |

## Rematches

I used the [previous six games](../roles/) to debug the player. It now rechecks a hard-to-read key at higher contrast. It distinguishes a jump reminder from a start prompt, checks that rings on a board mark the complete set of legal moves and checks the target color against the scoring and penalty instructions.

I kept the original recordings for #389 and #397. Revision 8 scored in all six rematches, beating both earlier players in five. On [Ochre Ridge](rematch/field-596.jpg) the previous revision missed Enter. This time it tied both earlier players with a safe reveal at 1.05 seconds. All 894 decisions reproduced.

| Game | #389 | #397 | Revision 8 |
| --- | --- | --- | --- |
| Dune Post | idle | idle | 0.45 / 2.50 / 8 |
| Harbor Lift | idle | idle | 0.45 / 1.80 / 8 |
| Buoy Patrol | idle | idle | 0.55 / 1.15 / 8 |
| Fourfold | – / – / 0 | – / – / 0 | 0.45 / 1.25 / 6 |
| Juniper Club | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 0.85 / 8 |
| Ochre Ridge | 0.45 / 1.05 / 1 | 0.45 / 1.05 / 1 | 0.45 / 1.05 / 1 |

[Jumping](rematch/runner-596.jpg) · [21 deliveries](rematch/drag-596.jpg) · [72 hits](rematch/aim-596.jpg) · [Legal captures](rematch/discs-596.jpg) · [Scores](rematch/results.json) · [Replay](rematch/trial-replay.json) · [Camera archives](rematch/cameras/)

## Timing on archived openings

One response on an older recorded opening took **400.336 ms** while other validation jobs were running. That exceeded the 200 ms limit. I repeated the complete 96-opening audit by itself. The slowest response took **39.042 ms**. The notebook, source, inputs, decisions and first differences matched across the two audits. The compiler produced different native binary hashes in the two builds. The verifier pins both reports and checks the eight helper names and the source hashes. Both timings are available below.

[Concurrent audit](concurrent-audit.json) · [Isolated repeat](trial-audit.json) · [Verifier](verify.py)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The [patch](readout.patch) applies to the seventh player. The installed builder and two separate builds produced the same bytes. The notebook measured 1,047,878 bytes in the offline upload check.

The player passed 1,112 installed tests, 230 regressions and 270 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The seven earlier prompt sets are development data. It got 162/168 correct starts on those and held back on all 168 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../roles/prepare.py new ../.. ../roles/build.json "$out/seventh"
python -I -B "$out/seventh/archive.py" unpack ../roles/fresh/cameras "$out/seventh"
for test in caption penalty hints legend
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/seventh" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
for role in ranked reference trial
do
    case "$role" in
        ranked) path="$RANKED" ;;
        reference) path="$PARENT" ;;
        trial) path="$book" ;;
    esac
    python -I -B ../openings.py ../.. "$KIT" "$path" prompts "$out/$role-openings.json"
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
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
```

The rematch uses the original controls and both earlier recordings. The independent series uses 18 new recordings. Rebuild the scoring checks, restore each archive, verify every decision and render the videos with the following commands. Native compilation and encoding can give different hashes on other systems.

```sh
for series in rematch new
do
    lab="$out/$series"
    if [ "$series" = rematch ]
    then
        pin=9348b5b50ef7404c4915c15a638d760386421f5823b18cf44e4cdb19d95d6558
        folder=rematch
        roles=trial
    else
        pin=ce889e8bde0ea7bf45e14fddc2880da9dcd34f975836a39eb489aae92a118f5a
        folder=fresh
        roles="ranked reference trial"
    fi
    python -I -B prepare.py "$series" ../.. build.json "$lab"
    python -I -B "$lab/archive.py" unpack "$folder/cameras" "$lab"
    cp "$folder/registration.json" "$lab/"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
    python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
    python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
    cmp "$folder/results.json" "$lab/results.json"
    for role in $roles
    do
        case "$role" in
            ranked) path="$RANKED" ;;
            reference) path="$PARENT" ;;
            trial) path="$book" ;;
        esac
        python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$path" "$lab/$role-replay.json" --registration "$pin"
    done
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$folder.mp4" --series "$series" --registration "$pin" > "$out/$folder.json"
    cmp "../../../media/practice-demos/play-the-round/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```
