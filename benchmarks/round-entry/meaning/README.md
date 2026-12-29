# Is that board ready to play?

I scored in **three of six** new practice games. The fourth #398 player beat my Kaggle entry (#389) and the more recent reference (#397) in two games each, tied them in four and lost none. That meets the live target. It still missed two of the 18 required first replies on new instructions.

[Watch the first attempts](../../../media/practice-demos/board-previews/fresh.mp4) · [Watch the rematches](../../../media/practice-demos/board-previews/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181287021) · [Game registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181328919) · [Thresholds](summary.json)

## Six first attempts

I recorded the confirmed start time in seconds, the time of the first point in seconds and the final score, in that order. A dash means the event never happened. Idle means the player skipped every decision. I counted up to eight visible outcomes per game from distinct actions after launch.

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Roof Stride | idle | idle | idle |
| Parcel Dot | idle | idle | 0.45 / – / 0 |
| Orbital Patrol | idle | idle | idle |
| Garden Four | idle | idle | 0.45 / 1.25 / 6 |
| Pine & Ink | 0.45 / 0.95 / 2 | 0.45 / 0.95 / 2 | 0.45 / 0.95 / 4 |
| Blast Basin | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 | 0.45 / 1.15 / 1 |

In Garden Four the player [placed six discs](fresh/columns-596.jpg). Both older players waited. In Pine & Ink it [made four legal captures](fresh/discs-596.jpg), twice as many as either older build. Each capture counted once regardless of how many discs changed color. In Blast Basin all three [revealed one safe tile](fresh/field-596.jpg).

Parcel Dot got a start key and no drag. Roof Stride and Orbital Patrol were idle ties. Each game had a separate control that could start and visibly score. I checked matching pictures up to the first different decision. The 18 runs supplied 10,728 camera frames at 20 Hz and 2,664 subsequent receipts. Every player made 149 replies per run under 200 ms. The slowest took 75.534 ms. All 2,682 decisions matched on replay.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Cameras](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json)

## What changed

Earlier builds sometimes saw a board behind the start prompt and clicked a square. The game was still waiting for a key. The new player checks the pictured key before making a board move. It looks for a receipt, release and a change on screen. In a drag game where the pieces stay put, it checks that the key prompt disappeared and the pieces are still visible. I also changed how it recognizes printed letters, binds instructions to controls and tracks moving targets.

[Board tests](test_preview.py) · [First playable frame](test_first_play.py) · [Key recognition](test_letters.py) · [Instructions](test_intent.py) · [Mouse actions](test_gestures.py)

## Development rematches

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Frostbound | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.15 / 8 |
| Parcel Press | idle | idle | 0.45 / 1.80 / 8 |
| Signal Pond | idle | idle | 0.50 / 1.10 / 8 |
| Clay Lines | – / – / 0 | – / – / 0 | – / – / 0 |
| Jade Court | – / – / 0 | – / – / 0 | 0.45 / 0.95 / 2 |
| Moon Survey | – / – / 0 | – / – / 0 | 0.45 / 1.15 / 1 |

I reused the controls, seeds and both older recordings from the [third independent series](../transfer/fresh/results.json). The new player made progress in five games, up from one. In Clay Lines it clicked the board while the game waited for Enter. The reader mistook the shape of the printed key for a possible match with “Timer.”

The games’ own counters at frame 596 showed [13 obstacles cleared](rematch/runner-596.jpg), [22 deliveries](rematch/drag-596.jpg) and [71 hits with no misses](rematch/aim-596.jpg). I kept the same eight-point cap in the comparison.

I kept the [incomplete Jade Court recording](rematch/invalid.json). It received 148 turns and missed frame 8. I repeated only that run with the same player, seed and settings. All six valid runs reproduced 894 decisions. [Rematch scores](rematch/results.json) · [Replay](rematch/trial-replay.json) · [Camera archives](rematch/cameras/)

## Opening instructions

I froze the notebook before three other agents wrote six games and 48 opening instructions. The instructions test the first decision on an existing camera view. The live games have their own instructions and new pictures.

The fourth player recognized **16 of 24** supported starts and waited on all 24 adverse prompts. It needed 18 and 24. #389 and #397 each got one start and waited on all 24 controls. The fourth player recognized 70 of the 72 earlier prompts and waited on all 72 adverse prompts. Those were development examples. [Prompts](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [#398](trial-openings.json)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The builder reproduces the previous player and applies this [patch](meaning.patch). I rebuilt the notebook three ways, including the installed builder. Each produced the same bytes. The offline upload measured 1,032,988 bytes.

The candidate passed 1,112 installed tests, 230 regressions and 204 focused checks. It preserved 78 complete 40-turn traces out of 96. I verified all 6,109 decisions from 41 earlier recordings, 447 puzzle decisions and 596 starter turns and pictures. [Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
for test in letters gestures intent preview
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
    cmp "$test-tests.json" "$out/$test-tests.json"
done
python -I -B ../transfer/prepare.py new ../.. ../transfer/build.json "$out/third"
python -I -B "$out/third/archive.py" unpack ../transfer/fresh/cameras "$out/third"
python -I -B test_first_play.py "$out/current/modules" "$KIT" "$out/third" "$out/first_play-tests.json"
cmp first_play-tests.json "$out/first_play-tests.json"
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
        pin=f7de12dee257dc38429542b5e1a95dacb9fa914a04a3753ffb2522f299d526dd
        folder=rematch
        roles=trial
    else
        pin=5709a783eea63da310e7c1a8bb4f125856d14215534998bf0fe12f29e662d9a1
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
    cmp "../../../media/practice-demos/board-previews/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```
