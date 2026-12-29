# Reading the start key one letter at a time

I tried the third #398 player on six new games. It jumped eight crates in Frostbound, started Parcel Press and scored zero in everything else. Both #389, the Kaggle entry, and #397, the previous reference, scored zero in all six. Each comparison ended **one win, five ties and zero losses**. I needed three games with points and two wins over #397.

[Watch the first attempts](../../../media/practice-demos/key-signs/fresh.mp4) · [Watch the rematches](../../../media/practice-demos/key-signs/rematch.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181085974) · [Game registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8181135622) · [Threshold checks](summary.json)

## First attempts

Each cell gives the confirmed start in seconds, first point in seconds and final score. A dash means the event never happened. Idle means all 149 decisions were skips. I counted visible results from actions after launch, up to eight per game.

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Frostbound | 0.45 / – / 0 | 0.45 / – / 0 | 0.45 / 2.15 / 8 |
| Parcel Press | idle | idle | 0.45 / – / 0 |
| Signal Pond | idle | idle | idle |
| Clay Lines | – / – / 0 | – / – / 0 | – / – / 0 |
| Jade Court | – / – / 0 | – / – / 0 | – / – / 0 |
| Moon Survey | – / – / 0 | – / – / 0 | – / – / 0 |

All three players tried a board move before pressing the start key in Clay Lines, Jade Court and Moon Survey. Parcel Press got one key press and no drag. In Signal Pond, the instruction to click the white triangle pointing right was enough to defeat the entire field.

Three other agents each wrote two games after the freeze. Separate scripted controls started and scored in all six. I registered each file, rule, seed and player order before running the three players once per game. I checked identical camera views until the first different decision. The 18 runs produced 10,728 pictures at 20 Hz, 2,682 matching replay decisions and 2,664 subsequent receipts. The slowest response took 52.83 ms against a 200 ms limit.

[Games](independent/games/) · [Controls](fresh/controls.json) · [Schedule](fresh/registration.json) · [Scores](fresh/results.json) · [Cameras](fresh/cameras/) · [Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json)

## What the reader saw

My old reader could mistake the word “Press” for “Enter.” The new one compares letters separately. I rendered the same captions at five sizes in each of six additional fonts and ran both readers on identical JPEGs. These counts measure recognition alone. The player also has to understand the instructions and decide whether it can act.

| Six additional fonts | Previous #398 | Third #398 |
| --- | ---: | ---: |
| Recognized the named key | 43/240 | 192/240 |
| Chose the wrong key | 0/240 | 0/240 |
| Accepted a sign naming two keys | 18/90 | 5/90 |
| Accepted a sign naming neither key | 0/240 | 2/240 |

The two false detections came from “Timer” in Futura. The five ambiguous signs used Andale Mono. [Caption results and errors](captions.json)

I also changed how SDCP separates a start instruction from what follows, tracks a runner on a continuous background and finds a board. It got all 48 earlier start instructions right and waited on all 48 adverse cases. On 48 new instructions it got **12 of 24** starts and waited on all 24 adverse cases. The target was 18 and 24. Both reference players recognized one start and acted on one adverse case. [New prompts](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [#398](trial-openings.json)

## Rematches

I used the same six games, controls, seeds and earlier-player recordings as the [second series](../followup/fresh/results.json). Only the third player played these games again. It scored in six, up from zero. It beat both earlier players in five and tied the sixth.

| Game | #389 and #397 each | #398 start | First point | #398 score |
| --- | ---: | ---: | ---: | ---: |
| Last Car West | 2 | 0.45 s | 2.60 s | 8 |
| Stamp Route | 0 | 0.45 s | 1.85 s | 8 |
| Tide Marks | 0 | 0.50 s | 1.10 s | 8 |
| Four Afloat | 0 | 0.45 s | 1.10 s | 6 |
| Tidepool | 0 | 0.40 s | 0.90 s | 2 |
| Shale Survey | 1 | 0.40 s | 1.10 s | 1 |

[Rematch scores](rematch/results.json) · [894 replayed decisions](rematch/trial-replay.json) · [Cameras](rematch/cameras/)

## Rebuild and replay

Use the [original environment](../README.md#rebuild-and-replay) with `RUNS`, `RANKED` for #389 and `PARENT` for #397. Run from this folder. The builder reconstructs the previous revision, applies the [patch](transfer.patch) and stores the targeting module in the notebook’s existing lossless format. The offline upload measured 1,022,346 bytes.

I reproduced the notebook byte for byte and passed 1,112 installed tests, 230 regressions and 173 focused checks. The player retained 78 complete traces from 96 openings, matched 6,109 decisions in 41 games, 447 puzzle actions and 596 starter actions and pictures. [Build](build.json) · [Tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
for test in conditions sign play lanes
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/$test-tests.json"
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
        pin=e2121a5185db7598b1daea53cee22a87e5a8c67664a998b463069e0f544adb79
        folder=rematch
        roles=trial
    else
        pin=936a797fee2c0ac12fcaf1487c18f9309b9fc3878461229b813eab2bf5950785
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
    python -I -B film.py "$lab" ../.. "$KIT" "$out/$folder.mp4" --series "$series" > "$out/$folder.json"
    cmp "../../../media/practice-demos/key-signs/$folder.mp4" "$out/$folder.mp4"
    cmp "$folder.json" "$out/$folder.json"
done
```

For the caption comparison, use the same macOS fonts and Pillow version recorded in [the measurements](captions.json). Compare image hashes and classification counts. Timing varies across runs.

```sh
python -I -B ../followup/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
for build in previous current
do
    python -I -B captions.py "$out/$build/modules" "$KIT" /System/Library/Fonts "$out/$build.json"
done
```
