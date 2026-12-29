# Can SDCP get past the opening screen?

I ran the same notebooks on six familiar games and six independently written ones. On the familiar games, #398 scored in 12 of 12 rounds. On the new games, it started one and scored in zero. #389 and #397 each started two and also scored in zero. These are local practice results.

[Six first attempts](../../media/practice-demos/round-entry/fresh.mp4) · [Familiar games](../../media/practice-demos/round-entry/familiar.mp4) · [Player freeze](https://github.com/lucronn/sdcp/issues/398) · [Registration](https://github.com/lucronn/sdcp/issues/398#issuecomment-8180360414)

## Independent games

I froze #389, #397 and #398 before the new games or wording existed. Three other agents each wrote two games. Each knew the mechanics, how to start and the visible scoring convention. I checked that a separate control could enter and earn a point in each game. A control uses a known working input sequence to verify the fixture. It sits outside the player comparison.

I gave each notebook one 30-second run on each game. The order rotates through all six permutations. The photographs and action receipts are the evidence for the scores. A point requires a distinct gameplay action after entry and release, followed by a new light on the game’s eight-place scoreboard. A jump must clear an obstacle, a drop must reach its destination, and a click must hit a red target, settle a disc, capture a disc or reveal a safe tile. I count up to eight points per game.

Each cell gives **entry time / first point time / final points**. Times are seconds from the start of the recording. A dash means the player never scored. Idle means it skipped every turn.

| Game | #389 | #397 | #398 |
| --- | --- | --- | --- |
| Pier Dash | 0.40 / — / 0 | 0.40 / — / 0 | Idle |
| Drop Station | Idle | Idle | Idle |
| Beacon Drift | Idle | Idle | Idle |
| Kiln Four | Idle | Idle | Idle |
| Ink & Ivory | 0.40 / — / 0 | 0.40 / — / 0 | 0.40 / — / 0 |
| Slate Hollow | Idle | Idle | Idle |

#398 tied all six games against #397. It also tied all six against #389. On Drop Station, Beacon Drift, Kiln Four and Slate Hollow, all three players stayed idle. On Pier Dash, both earlier versions started and #398 waited. On Ink & Ivory, all three started and never made a move.

I replayed 2,682 decisions from 18 rounds and checked 10,728 pictures and 2,664 subsequent action receipts. The longest response took 25.083 ms. Every pair of players saw identical pictures up to the first different decision.

The target was progress in three games, at least two higher scores than #397 and no lower scores. #398 missed both the progress and win targets. [Measured results](fresh/results.json) · [Independent controls](fresh/controls.json) · [Schedule, files and seeds](fresh/registration.json) · [Threshold checks](summary.json)

[Replay #389](fresh/ranked-replay.json) · [Replay #397](fresh/reference-replay.json) · [Replay #398](fresh/trial-replay.json) · [Games and rules](independent/games/) · [Camera archives](fresh/cameras/)

## Why the lighthouse stopped the runner

![Unedited first runner frame with a yellow Press SPACE sign and a striped lighthouse at the right](key-frame.jpg)

At 0.20 seconds the key reader found the word SPACE on the yellow panel. It also read the red stripe on the lighthouse as both Space and Enter. The reader requires exactly one distinct key, so it waited. The original JPEG above comes directly from #398’s first request.

| Image region in pixels | Read as | Match error |
| --- | --- | ---: |
| Sign, x 283–345 and y 201–215 | Space | 0.209 |
| Stripe, x 557–579 and y 171–184 | Enter | 0.303 |
| Same stripe | Space | 0.304 |

All three errors were below the reader’s 0.33 cutoff. [Match trace](key-matches.json) · [Reproduce the trace](key_matches.py)

On the other games I traced the first decision where the player stopped. The drag reader counted repeated mentions of red and blue as four colors. The column reader missed an instruction to play the first disc. The launch reader missed the aiming and minefield instructions. On Ink & Ivory, the board reader included the border in its estimate of the grid. That put samples from 34 cells outside its surface check. [Paths through the player](fresh/trial-replay.json)

## What changed

#397 could play a game when the instructions said “start” one way and spend the whole round waiting when they said it another way. I split the launch instruction from the rules for the next move. The new reader checks the pictured key or button. Before it plays, it looks for the input receipt, release and a visible change to the playfield. I also changed how it reads a column move, a capture and a safe reveal. [Player patch](entry.patch) · [Build](build.json)

## The same pictures, different words

Changing nine launch decisions and getting past two early board stalls brought full 40-turn matches from 69 to 78 of 96. The player kept all 69 previous matches. The originals stayed at 14/16, the layout changes at 42/48 and the rewrites went from 13/32 to 22/32. Two aiming runs differed by one pixel at frame 52. An exact replay ends at the first difference, so I used a browser to see where the shots landed. [Before](reference-audit.json) · [After](trial-audit.json) · [Varying the start, controls and objective](split.json)

### Familiar games

I ran both instruction rewrites in each of six games for 30 seconds per player. #397 entered 3 of the 12 rounds. It scored in one. #398 entered all 12 at 0.40 seconds and scored in every one. The table gives #398’s time to its first verified outcome from the beginning of the recording. Both rewrites produced the same timing and count.

| Outcome | #397 A / B | #398 A / B | First point |
| --- | ---: | ---: | ---: |
| Obstacles cleared after a jump | 0 / 0 | 25 / 25 | 6.10 s |
| Completed drops | 0 / 0 | 8 / 8 | 1.25 s |
| Red targets hit | 0 / 0 | 14 / 14 | 0.80 s |
| Settled player discs | 0 / 0 | 8 / 8 | 0.95 s |
| Legal capture moves | 0 / 0 | 31 / 31 | 0.90 s |
| Safe squares uncovered | 69 / 0 | 69 / 69 | 1.10 s |

The first column-game recording failed the original grader at frame 18. A status message wrapped and moved the board down 25 pixels. I kept the original recording, read all 42 empty cells again at the new position and checked the following move and computer response. The check rejects a damaged cell and a changed board. Across both players, all 3,576 decisions reproduced. The slowest took 54.904 ms. [Camera comparison](live/comparison.json) · [Board check](live/trial/scores.json) · [Player replay](live/trial/replay.json)

### Independent openings

Three separate authors wrote four supported and four adverse instructions for each family after I published the notebook hashes and thresholds. They knew the rules and inputs. They had no access to the player or earlier fixtures. I substituted their instructions on the same first four pictures. Each test used a fresh player.

| Family | #389 | #397 | #398 |
| --- | ---: | ---: | ---: |
| Runner | 1 | 1 | 2 |
| Drag | 1 | 1 | 1 |
| Aim | 0 | 0 | 0 |
| Columns | 1 | 1 | 3 |
| Disc capture | 1 | 1 | 3 |
| Minefield | 1 | 1 | 3 |
| Total out of 24 | 5 | 5 | 12 |

The target was 18 correct starts and zero inputs on 24 adverse prompts. Each player waited on all 24 adverse prompts. #398 kept four of #397’s five correct responses, gained eight and lost the third drag prompt. [Instructions](prompts/) · [#389](ranked-openings.json) · [#397](reference-openings.json) · [#398](trial-openings.json)

I traced the 12 misses after play. Eight failed to parse the start, two failed an earlier check for automatic running and two parsed the start but withheld it because the reader could not identify the drag. When I checked the same pictures directly with the reader, it recognized all eight required keys and located the play icon on all four click cases. That test uses the familiar screenshots. The six new games changed the pictures as well. [Diagnostic](diagnosis.json) · [Replay the decision paths](diagnose.py)

## Verification

Two clean patch builds and the installed build gave the same notebook. The offline serialization measured 1,042,598 bytes. I verified 1,112 installed tests, 230 regression tests, 77 road checks and 33 new tests. I repeated 6,109 decisions from 41 recordings, 447 puzzle actions and 596 starter decisions and picture comparisons. [Qualification](qualification.json) · [Installed tests](tests.json) · [History](history.json) · [Starter comparison](stock-comparison.json) · [Serialization](serialization.json)

## Rebuild and replay

I used Python 3.12.11, NumPy 2.5.5, Pillow 13, Polars 2.2, PyArrow 26, the GGA 1.3 SDK, a C compiler and FFmpeg 8.1 with libx264. Start in this directory. Set `RUNS` to the competition runs folder, `RANKED` to the #389 notebook and `PARENT` to the notebook built in the #397 instructions. Supply the practice kit and source files from the same installation. [Build #389](../first-moves/README.md#rebuild-and-replay) · [Build #397](../road-edges/README.md#rebuild-and-replay)

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
book="$out/current/sdcp-contest.ipynb"
pin=449fa93167ccff6edcbb5d345431cbb924870165a6baf55be31c5b55554e9ce2
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/current"
cmp build.json "$out/current/build.json"
for test in entry pointer_rules board_rules
do
    python -I -B "test_$test.py" "$out/current/modules" "$KIT" "$out/$test.json"
    cmp "qualified-$test.json" "$out/$test.json"
done
python -I -B qualification.py . > "$out/qualification.json"
cmp qualification.json "$out/qualification.json"
```

### Fixed pictures and new instructions

The development audit stops at the first different tool or argument. The independent reader checks a single reply to the four opening pictures. Compare actions and case identities across machines. Timing fields can vary.

```sh
for role in ranked reference trial
do
    case "$role" in
        ranked) path="$RANKED" ;;
        reference) path="$PARENT" ;;
        trial) path="$book" ;;
    esac
    python -I -B openings.py .. "$KIT" "$path" prompts "$out/$role-openings.json"
    if [ "$role" != ranked ]
    then
        python -I -B ../combined-briefs/audit.py .. "$KIT" "$path" "$out/$role-audit.json" --fresh ../number-instructions/independent.json
    fi
done
python -I -B split.py .. "$KIT" "$PARENT" "$out/reference-audit.json" "$out/split.json"
python -I -B diagnose.py .. "$KIT" "$book" . > "$out/diagnosis.json"
cmp diagnosis.json "$out/diagnosis.json"
```

### Recreate the familiar comparison

Each of the six archives holds two pairs of recordings. The settings pin both instruction variants, the source games and the recorder.

```sh
live="$out/live"
python -I -B - "$live" <<'PY'
from pathlib import Path
import sys
import tarfile

dest = Path(sys.argv[1])
dest.mkdir()
for path in sorted(Path("live/cameras").glob("*.tar.xz")):
    with tarfile.open(path) as archive:
        archive.extractall(dest, filter="data")
PY
for role in reference trial
do
    path="$PARENT"
    if [ "$role" = trial ]
    then
        path="$book"
    fi
    cp "live/$role/settings.json" "$live/$role/"
    python -I -B familiar_score.py grade .. "$KIT" "$live" "$role"
    python -I -B familiar_score.py replay .. "$KIT" "$live" "$role" "$path"
    cmp "live/$role/scores.json" "$live/$role/scores.json"
    cmp "live/$role/replay.json" "$live/$role/replay.json"
done
python -I -B familiar_score.py compare .. "$KIT" "$live"
cmp live/comparison.json "$live/comparison.json"
python -I -B film.py "$live" .. "$out/familiar.mp4" > "$out/familiar.json"
```

### Recreate the six independent comparisons

The preparation script checks and adapts the published three-way circuit, copies each game and binds the player hash. The archives include the six control recordings. The grader reads the camera, checks actions against input receipts and verifies the identical opening of each pair. The replay runs the actual notebook against every recorded request.

```sh
F="$out/fresh"
python -I -B independent/prepare.py .. build.json "$F"
python -I -B "$F/archive.py" unpack fresh/cameras "$F"
cp fresh/registration.json "$F/"
python -I -B "$F/grade.py" "$F" .. "$KIT" "$F/controls.json" --controls
cmp fresh/controls.json "$F/controls.json"
python -I -B "$F/test_circuit.py" "$F" .. "$KIT"
python -I -B "$F/grade.py" "$F" .. "$KIT" "$F/results.json" --registration "$pin"
cmp fresh/results.json "$F/results.json"
python -I -B key_matches.py "$F" "$out/current/modules" "$KIT" "$out/key-frame.jpg" > "$out/key-matches.json"
cmp key-matches.json "$out/key-matches.json"
cmp key-frame.jpg "$out/key-frame.jpg"
for role in ranked reference trial
do
    case "$role" in
        ranked) path="$RANKED" ;;
        reference) path="$PARENT" ;;
        trial) path="$book" ;;
    esac
    python -I -B "$F/replay.py" "$F" .. "$KIT" "$path" "$F/$role-replay.json" --registration "$pin"
done
python -I -B summary.py . --registration "$pin" > "$out/summary.json"
cmp summary.json "$out/summary.json"
python -I -B independent/film.py "$F" .. "$KIT" "$out/fresh.mp4" --registration "$pin" > "$out/fresh.json"
cmp ../../media/practice-demos/round-entry/familiar.mp4 "$out/familiar.mp4"
cmp ../../media/practice-demos/round-entry/fresh.mp4 "$out/fresh.mp4"
```

The MP4 comparisons use the same encoder and fonts. Native helper hashes and video bytes can vary with the toolchain. The [familiar receipt](familiar.json) and [independent receipt](fresh.json) identify the published encodes.

### Play a new local series

Use a fresh output folder and the SDK browser for a new series. The freeze step writes a new registration after the controls succeed. Use its printed hash when grading those recordings.

```sh
run="$out/new"
python -I -B independent/prepare.py .. build.json "$run"
for mode in prove freeze play
do
    python -I -B "$run/circuit.py" "$mode" "$run" .. "$KIT" "$SOURCE" "$RANKED" "$PARENT" "$book"
    if [ "$mode" = prove ]
    then
        python -I -B "$run/grade.py" "$run" .. "$KIT" "$run/controls.json" --controls
    fi
done
```
