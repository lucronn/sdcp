# Five starts and two scoring games

SDCP started **five of six new games**. It cleared eight gates for the comparison in Dusk Dash and placed six discs in Plum Four. It beat both #389, my current Kaggle entry, and #397, the prior reference, twice each. Four ties and zero losses against each. The target was three games with points, two wins over #397 and zero losses. I was one game short.

[First attempts](../../../media/practice-demos/after-start/fresh.mp4) · [Rematches](../../../media/practice-demos/after-start/rematch.mp4) · [Frozen notebooks](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181658105) · [Registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181698270) · [Thresholds](summary.json)

## Six first attempts

Each cell gives the start time and the first point in seconds, then the final score. A dash means the event never happened. Idle means all 149 replies were skips. I counted up to eight distinct successful actions taken after launch.

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Dusk Dash | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.65 / 8 |
| Parcel Post | idle | idle | idle |
| Buoy Patrol | idle | idle | 0.55 / – / 0 |
| Plum Four | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 1.20 / 6 |
| Jade Turn | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Strata | – / – / 0 | – / – / 0 | 0.45 / – / 0 |

All three players started Dusk Dash and Plum Four. Only the new one went on to [clear gates](fresh/runner-596.jpg) and [place discs](fresh/columns-596.jpg). It entered Buoy Patrol, Jade Turn and Strata but never sent another gameplay input. [Parcel Post](fresh/drag-596.jpg) was an idle tie.

Three independent authors each wrote two original games and 16 instructions after I froze the notebooks. Each scripted control had to start and score before I registered the rules, seeds and order. Each player had one 30-second run per game. I verified identical camera views until the first different action. Across the 18 runs I checked 10,728 camera pictures at 20 Hz and 2,664 subsequent receipts. All 2,682 decisions matched on replay. The slowest response took 109.393 ms against a 200 ms limit.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Cameras](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json)

## What changed

In Fourfold, the player used to wait for the computer before taking its first turn. Now it reads which action the wait follows. It also distinguishes a restart after a win or loss from an instruction to start the current round.

Mesa Mail printed Space twice. One prompt disappeared when the round started. The other stayed on the screen to explain how to jump. SDCP now tracks the label that disappeared and looks for the running surface under the player. I also changed how the player recognizes the object to move and where to release it.

[Turn order and restart tests](test_board_scope.py) · [Jump tests](test_runner.py) · [Mouse tests](test_mouse.py)

## New instructions

I kept the original starting pictures and tested 24 new ways to start and 24 instructions that required waiting. SDCP got **19/24** starts with **zero false starts**, above the 18 and zero threshold. #389 and #397 got one each. Both waited on all 24 adverse cases.

The new player recognized three of four runner starts, all four drag starts, two aiming starts, three column starts, all four disc starts and three minefield starts. [Prompts](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [#398](trial-openings.json)

## Development rematches

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Mesa Mail | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.50 / 8 |
| Parcel Press | idle | idle | 0.45 / 1.75 / 8 |
| Signal Sweep | idle | idle | 0.55 / 1.15 / 8 |
| Fourfold | idle | idle | 0.45 / 1.25 / 6 |
| Jade & Ivory | – / – / 0 | – / – / 0 | 0.45 / 0.95 / 2 |
| Deep Survey | idle | idle | 0.45 / 1.15 / 1 |

On the previous set of games the fifth revision scored in one. The sixth revision scored in all six. I used the same controls and the original recordings of #389 and #397. The new player beat each one six times. I replayed all 894 new decisions.

At the end of the 30 seconds the games' own counters showed [10 gates cleared](rematch/runner-596.jpg), [22 deliveries](rematch/drag-596.jpg) and [72 consecutive hits](rematch/aim-596.jpg). I kept the eight-point cap in the comparisons. [Scores](rematch/results.json) · [Replay](rematch/trial-replay.json) · [Cameras](rematch/cameras/)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The [patch](scope.patch) applies to the fifth player. The installed builder and two separate builds produced the same bytes. The notebook measured 1,042,100 bytes in the offline upload check.

The player passed 1,112 installed tests, 230 regressions and 241 focused checks. It retained 78 full 40-turn traces across 96 recorded openings. It matched all 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures. The five earlier prompt sets are development data. It got 116/120 correct starts on those and held back on all 120 adverse cases.

[Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Opening audit](trial-audit.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B ../confidence/prepare.py new ../.. ../confidence/build.json "$out/fifth"
python -I -B "$out/fifth/archive.py" unpack ../confidence/fresh/cameras "$out/fifth"
for test in board_scope runner mouse
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/fifth" "$out/$test-tests.json"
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
        pin=6b82c33f64e0a8a7415c324f1cdfbeca9640d9a13467b169f4a5c6a1e0f9c3b9
        folder=rematch
        roles=trial
    else
        pin=87dd9e914c8085a43d993c537e0cbca64f7d7540348666679be8f442717146fb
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
    cmp "../../../media/practice-demos/after-start/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```
