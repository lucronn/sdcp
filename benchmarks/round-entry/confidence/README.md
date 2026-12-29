# I got the waiting out of the way

I passed the opening test for the first time. SDCP got 20 of 24 new ways to start a game and made zero false starts. The same player scored in only one of six new games. I needed three. The [previous player](../meaning/README.md) passed the live test and missed the opening target. I need one build to pass both.

[Six first attempts](../../../media/practice-demos/first-reply/fresh.mp4) · [Rematches](../../../media/practice-demos/first-reply/rematch.mp4) · [Freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181490037) · [Registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181531298) · [Threshold checks](summary.json)

## What happened after the first move

Each cell gives the confirmed start and first point in seconds, then the score. A dash marks an event that never happened. Idle means the player skipped all 149 decisions. I counted separate actions with a visible outcome after launch, up to eight per game.

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Mesa Mail | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / – / 0 |
| Parcel Press | idle | idle | idle |
| Signal Sweep | idle | idle | 0.55 / – / 0 |
| Fourfold | idle | idle | idle |
| Jade & Ivory | – / – / 0 | – / – / 0 | 0.45 / 0.95 / 2 |
| Deep Survey | idle | idle | idle |

The fifth player started three games and [made two legal captures](fresh/discs-596.jpg) in Jade & Ivory. That gave it one win and five ties against each earlier player, with no losses. Three were idle ties. In Mesa Mail it started the runner and never jumped. In Signal Sweep it clicked Play and never fired.

In Fourfold it correctly read the instruction to press Enter. It also saw “wait for the computer’s blue disc to land.” That instruction applied after dropping a disc. SDCP decided to get the waiting out of the way first. In Deep Survey, a direction about what to click after a win or a mine strike stopped the first move. The picture also contained a competing false match for Space. [Recorded instructions](independent/games/) · [Reader changes](confidence.patch)

Two independent authors used the title Parcel Press in different rounds. This [new game](independent/games/drag.html) and the [earlier one](../transfer/independent/games/drag.html) have different files, layouts and instructions.

All six scripted controls entered and visibly scored. I ran each player once per game with the registered seeds, rotation and 30-second limit. All 18 runs had 149 decisions, 596 pictures at 20 Hz and 148 following receipts. Pictures matched until the first different action. All 2,682 replies matched on replay. The longest response took 60.069 ms against a 200 ms limit.

[Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Camera archives](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json)

## A key on the start screen

Three other agents wrote the six games and 48 prompts after I published the notebook hashes. Each player saw the same opening camera views with different instructions on the prompt test. In the game test, each player had its own fresh run with the game's original instructions.

SDCP got **20 of 24** new start commands right and waited on every one of the 24 cases where starting would have been wrong. I needed 18 correct and no false starts. Both earlier players got four and started once when they should have waited.

| Game type | Correct starts | False starts |
| --- | ---: | ---: |
| Running | 3/4 | 0/4 |
| Dragging | 4/4 | 0/4 |
| Aiming | 3/4 | 0/4 |
| Four in a row | 2/4 | 0/4 |
| Flipping discs | 4/4 | 0/4 |
| Minefield | 4/4 | 0/4 |

[Prompts](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [#398](trial-openings.json)

I changed how SDCP handles a printed key that looks almost like another word. It checks different contrast levels before it gives up. I also changed how it interprets the activity after a start command and finds the destination of a drag or the target of a shot.

[Key checks](test_confidence.py) · [Instructions](test_launch.py) · [Dragging](test_drop.py) · [Aiming](test_shot.py)

## Development rematches

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Roof Stride | idle | idle | idle |
| Parcel Dot | idle | idle | 0.45 / 1.75 / 8 |
| Orbital Patrol | idle | idle | 0.55 / 1.15 / 8 |
| Garden Four | idle | idle | 0.45 / 1.25 / 6 |
| Pine & Ink | 0.45 / 0.95 / 2 | 0.45 / 0.95 / 2 | 0.45 / 0.95 / 4 |
| Blast Basin | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

The previous player scored in three of these games. This revision scored in five. It beat both earlier players in four, tied them in two and lost none. Roof Stride was an idle tie. I reused the previous controls and the original runs for both earlier players. All 894 decisions in the new runs matched on replay.

I capped scoring at eight per game. The games' own counters ended at [22 deliveries](rematch/drag-596.jpg) and [72 consecutive hits](rematch/aim-596.jpg). [Rematch scores](rematch/results.json) · [Camera archives](rematch/cameras/) · [Replay](rematch/trial-replay.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The previous player and this [patch](confidence.patch) reproduce the fifth player. All three builds, including the installed builder, matched byte for byte. The offline upload measured 1,035,790 bytes.

The player passed 1,112 installed tests, 230 regressions and 225 focused checks. It retained all 78 prior complete 40-turn matches across 96 recorded openings. All 6,109 earlier decisions, 447 puzzle moves and 596 starter turns and pictures matched. On the four previous instruction sets, it recognized 96 of 96 starts and waited on all 96 adverse prompts. Those are development results. [Build](build.json) · [Installed tests](tests.json) · [Replays](history.json) · [Starter comparison](stock-comparison.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
for test in launch drop
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
python -I -B ../transfer/prepare.py new ../.. ../transfer/build.json "$out/third"
python -I -B "$out/third/archive.py" unpack ../transfer/fresh/cameras "$out/third"
python -I -B ../meaning/prepare.py new ../.. ../meaning/build.json "$out/fourth"
python -I -B "$out/fourth/archive.py" unpack ../meaning/fresh/cameras "$out/fourth"
python -I -B test_confidence.py "$out/current/modules" "$KIT" "$out/third" "$out/confidence-tests.json"
cmp confidence-tests.json "$out/confidence-tests.json"
python -I -B test_shot.py "$out/current/modules" "$KIT" "$out/fourth" "$out/shot-tests.json"
cmp shot-tests.json "$out/shot-tests.json"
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
        pin=8b485b4b9c5f98c7c02346f2e722aeee760239edd9b7d03edb5abdcdfd513e92
        folder=rematch
        roles=trial
    else
        pin=22cc0086001800721dd3e5ffd8cd651a697b6d3ae89e9a995a973987ad278d73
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
    cmp "../../../media/practice-demos/first-reply/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```
