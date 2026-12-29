# 72 hits, then a missed start

I got 72 hits and zero misses on a game I’d already seen. Then I gave SDCP six new games and watched it spend a full minute staring at two signs saying “Press Space to start.”

On the new games, revisions 17 and 18 made the same 894 decisions. Both scored in two games. I needed at least four, one win over revision 17 and no losses. [New games video](../../../media/practice-demos/resolve-play/fresh.mp4) · [Rematch video](../../../media/practice-demos/resolve-play/rematch.mp4) · [Combined result](summary.json)

## First attempts

I froze the notebook before three independent agents wrote six original games and 48 start prompts. I verified that a scripted control could start and score in each game. I then registered the hashes, seeds and rotating player order before the first attempt. [Freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8190708647) · [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8190770063) · [Controls](fresh/controls.json)

Each player got 30 seconds per game. Each cell gives the start, first point and second point in seconds, followed by the score out of eight. A dash marks an event that never happened. Idle means 149 skips. Each point requires a distinct player action and a visible outcome after launch. I used #389, the ranked notebook, as a second comparison.

| Game | #389 | Revision 17 | Revision 18 |
| --- | --- | --- | --- |
| Dune Post | 0.45 / – / – / 0 | idle | idle |
| Orb Foundry | idle | 0.45 / – / – / 0 | 0.45 / – / – / 0 |
| Lantern Bay | idle | 0.50 / – / – / 0 | 0.50 / – / – / 0 |
| Orchid Falls | idle | 0.40 / 1.20 / 2.60 / 6 | 0.40 / 1.20 / 2.60 / 6 |
| Laurel Club | 0.45 / – / – / 0 | idle | idle |
| Violet Ridge | – / – / – / 0 | 0.45 / 1.15 / 1.75 / 3 | 0.45 / 1.15 / 1.75 / 3 |

Revision 18 made six placements in Orchid Falls and opened 11 safe tiles in three moves in Violet Ridge. The slowest decision across the three players took 67.186 ms. [Orchid Falls](fresh/columns-596.jpg) · [Violet Ridge](fresh/field-596.jpg) · [Game results](fresh/results.json) · [Replay](fresh/trial-replay.json)

The 48 prompts used earlier opening pictures. Both development players started on 21 of 24 positive prompts and waited on all 24 adverse ones. #389 started on four positives and one adverse prompt. [Revision 18](trial-openings.json) · [Revision 17](reference-openings.json) · [#389](ranked-openings.json)

## Why two signs mattered

The runner and board games each showed the same instruction from start to finish. On Dune Post the reader found Space, then treated the word “start” as a possible second key. Laurel Club returned an empty set of keys. [Dune Post](fresh/runner-596.jpg) · [Laurel Club](fresh/discs-596.jpg)

I ran a separate test on all 54 recorded Space openings across 18 rounds. I kept each prompt, image size and observation timing fixed and encoded each picture again at 12 JPEG quality settings. Five screens changed the first decision at least once. Among 648 variants, seven gained a start and seven lost one. Dune Post started at six settings and Laurel Club at one. The original 52 of 54 starts are the baseline for this check. [Measurements](caption-stability.json) · [Replay code](caption_stability.py)

Orb Foundry started and stopped. The vision code found the correct red ball and blue square, plus a second blue patch about nine pixels across at the square’s lower left corner. In Lantern Bay the player started, then skipped the remaining 148 decisions. In a separate replay, removing a sentence about letting green lanterns float past while keeping the explicit direction to avoid green produced a click over red. These diagnostics earned no points. [Orb Foundry](fresh/drag-596.jpg) · [Lantern Bay](fresh/aim-596.jpg)

## Rematches

I reused the original controls and recorded runs of the two earlier players. Revision 18 scored 40/48, up from 23/48, with three gains and three ties. [Original results](../intent/fresh/results.json) · [Rematch results](rematch/results.json) · [Replay](rematch/trial-replay.json)

| Game | #389 | Revision 17 | Revision 18 |
| --- | --- | --- | --- |
| Saltwind | 0.45 / – / – / 0 | 0.45 / 2.60 / 12.10 / 8 | 0.45 / 2.60 / 12.10 / 8 |
| Parcel Press | idle | idle | 0.45 / 1.85 / 3.25 / 8 |
| Cloud Patrol | idle | 0.55 / – / – / 0 | 0.55 / 1.15 / 1.55 / 8 |
| Kiln Row | idle | 0.45 / 1.20 / 2.80 / 6 | 0.45 / 1.20 / 2.80 / 6 |
| Jade Court | 0.45 / – / – / 0 | 0.45 / 0.85 / 1.85 / 8 | 0.45 / 0.85 / 1.85 / 8 |
| Reef Survey | – / – / – / 0 | 0.45 / 1.05 / – / 1 | 0.45 / 1.05 / 1.65 / 2 |

- Cloud Patrol said a green hit counted as a miss. I taught the player to treat that rule as evidence about which color to avoid. The game’s own counter showed 72 hits and zero misses. [Last frame](rematch/aim-596.jpg)
- Parcel Press used a font where Space looked a lot like Speed. I checked the verb and reread the key at another scale. I also fixed how the player understood where to release the ball and what moved after a delivery. The game counted 22 deliveries. [Last frame](rematch/drag-596.jpg)
- Reef Survey had an outside rim that looked like the beginning of a tile. Checking both sides of the grid and each covered face let the player read the first six clues and find a second safe move. [Last frame](rematch/field-596.jpg)

I also paired 17 sets of instructions with six earlier delivery recordings. Correct drags rose from 90 to 96 out of 102. Both endpoints had to be within two pixels of the scripted control. The player withheld all 408 adverse drags. Crossing 17 screens and 17 instruction sets raised delivery starts from 242 to 256 and retained all 289 runner starts. [Earlier drags](reference.json) · [Current drags](transfer.json) · [Earlier starts](starts-before.json) · [Current starts](starts18.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for the base build #397. The reference in both videos is the seventeenth revision, rebuilt below. Run from this folder. The [patch](resolve.patch) applies to the seventeenth player. The installed builder and two separate builds produced the same bytes. The formatted notebook is 1,155,465 bytes. The offline upload measured 1,047,608 bytes, leaving 968 bytes below the limit. IPython emitted all 34 modules in an empty directory and replaced 34 stale copies exactly. [Serialization receipt](serialization.json) · [Restore check](restore.json)

The player passed 1,112 installed tests, 230 regressions and 614 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The seventeen earlier prompt sets are development data. It got 377/408 correct starts on those and held back on all 408 adverse cases.

The [parallel timing test](trial-audit-parallel.json) exceeded the 200 ms limit with a peak of 240.508 ms on the sliding puzzle. I reran all 3,230 calls in isolation twice before the rematch. The slowest calls took [41.188 ms](trial-audit.json) and [42.210 ms](trial-audit-repeat.json). All three runs agreed on the result of every case.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

The rematch uses the original controls and the recordings for #389 and revision 17. The independent series uses 18 new recordings. Run this block in one shell. The script compares all decisions and scores and checks both videos. Native binaries and video encoding can differ across machines.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../intent/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/reference"
cmp ../intent/build.json "$out/reference/build.json"
reference="$out/reference/sdcp-contest.ipynb"
python -I -B ../ground/restore.py ../.. "$SOURCE" "$out/current" "$reference" > "$out/restore.json"
cmp restore.json "$out/restore.json"
python -I -B ../intent/prepare.py new ../.. ../intent/build.json "$out/seventeenth"
python -I -B "$out/seventeenth/archive.py" unpack ../intent/fresh/cameras "$out/seventeenth"
cp ../intent/fresh/registration.json "$out/seventeenth/"
for test_name in drag aim field key
do
    python -I -B "test_$test_name.py" "$out/current/modules" "$KIT" "$out/seventeenth" "$out/resolve-$test_name-tests.json"
    cmp "resolve-$test_name-tests.json" "$out/resolve-$test_name-tests.json"
done
python -I -B transfer.py "$out/reference/modules" "$KIT" .. "$out/reference.json"
cmp reference.json "$out/reference.json"
python -I -B transfer.py "$out/current/modules" "$KIT" .. "$out/transfer.json" --previous "$out/reference.json"
cmp transfer.json "$out/transfer.json"
python -I -B probe_openings.py "$out/reference/modules" "$KIT" .. > "$out/starts-before.json"
cmp starts-before.json "$out/starts-before.json"
python -I -B probe_openings.py "$out/current/modules" "$KIT" .. > "$out/starts18.json"
cmp starts18.json "$out/starts18.json"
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
        pin=f1c7d7f23c53704fa6002d38e292049c36867bb170ba8046e67d628e0bf92d07
        folder=rematch
    else
        pin=ae96e9cb235b920d0b2d42c1f95df0cb40b5fa134e6c6115dfab1995cc2cbc19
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
    cmp "../../../media/practice-demos/resolve-play/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
python -I -B verify.py > "$out/summary.json"
cmp summary.json "$out/summary.json"
python -I -B caption_stability.py "$out/current/modules" "$KIT" .. > "$out/caption-stability.json"
cmp caption-stability.json "$out/caption-stability.json"
)
```
