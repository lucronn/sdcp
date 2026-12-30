# SDCP 30 can walk

The game said “Hold to walk.” My AI sent 118 commands to press Space, most of them taps. It earned two points. I changed which timing it tries first. **39 commands earned 27 points.**

[Watch both runs in slow motion](https://lucronn.github.io/sdcp/#replay-8e7507186d62dd07) · [Download the video](../../../media/practice-demos/combined-movement/hold-to-walk.mp4) · [Four live games](live.json) · [Twelve-game comparison](panel.json)

## What changed at 0.60 seconds

Both players tap Space to start. They get four pictures every 200 ms. On the third set of pictures they can see movement, the start key has come back up and the controls say `[Hold] Walk`.

- Revision 29 tries a 0.1-second press every 0.4 seconds. The game applies the first one just after the picture at 0.80 seconds.
- Revision 30 tries a 1.3-second hold every 1.6 seconds. The first different picture arrives at 0.95 seconds. The two players are on opposite sides of the screen by six seconds.

The player already knew both timings. I put the long hold first when a high-score game gives one clear instruction to hold for movement. The tests cover walking, running, moving and advancing, along with counterexamples such as thrust, a second binding, an instruction to release, a missing picture and an invalid receipt. A new game resets the learned timing. [Movement change](movement.patch) · [Tests](test_movement.py)

At 51.15 and 51.20 seconds the top left shows 27. The judge takes the highest value it can read twice in a row from the same counter. The video uses the original pictures and the delivered key intervals. The totals count commands sent. Each player sent one last press at 59.8 seconds, when the recording ended before another receipt could arrive. [Earlier run](../score-feedback/games/antlion/result.json) · [Fresh run](recordings/antlion/capture.json)

## Twelve familiar games

One seed per game, one minute including retries. These are the same games and seeds I used to develop the changes. Each row shows the best confirmed points at one minute. The two-change player combines the earlier work on [reading turns](../tap-response/README.md) and [rising scores](../rising-score/README.md). Revision 30 adds the walking change. The timer taps every 0.4 seconds.

| Game | Start once | Timer | Revision 29 | Two changes | Revision 30 |
|---|---:|---:|---:|---:|---:|
| [JUMP ON](../one-key/games/jumpon/result.json) | 0 | 21 | 24 | 24 | 24 |
| [ZARTAN](../one-key/games/zartan/result.json) | 76 | 72 | 72 | 72 | 72 |
| [FORFOUR](../one-key/games/forfour/result.json) | 0 | 0 | 0 | 49 | **49** |
| [DESCENT S](../one-key/games/descents/result.json) | 43 | 90 | 90 | 90 | 90 |
| [TEETER](../one-key/games/teeter/result.json) | 35 | 27 | 31 | 31 | 31 |
| [FROOOOG](../one-key/games/froooog/result.json) | 0 | 5 | 4 | 4 | 4 |
| [TILTED](../score-feedback/games/tilted/result.json) | 91 | 98 | 99 | 99 | 99 |
| [ANTLION](../score-feedback/games/antlion/result.json) | 10 | 5 | 2 | 2 | **27** |
| [TTFENCE](../score-feedback/games/ttfence/result.json) | 0 | 2,584 | 2,584 | 2,584 | 2,584 |
| [MONJUM](../score-feedback/games/monjum/result.json) | 0 | 29 | 8 | 8 | 8 |
| [ROLFRG](../score-feedback/games/rolfrg/result.json) | 276 | 146 | 146 | 460 | **460** |
| [FLOATER](../score-feedback/games/floater/result.json) | 105 | 145 | 139 | 139 | 139 |

Revision 30 improved three scores and tied nine against revision 29. It beat the timer in six games, up from three. The timer still won FROOOOG, MONJUM and FLOATER. Starting once and leaving the keyboard alone still beat me in ZARTAN and TEETER. [First draw](../one-key/registration.json) · [Second draw](../score-feedback/registration.json) · [Earlier rematches](../score-feedback/repeat.json)

I ran both builds against the recorded pictures. Every action had to match the recording through all 299 decisions. The walking change restored revision 28’s result in ANTLION. The other 3,289 decisions matched the two-change player. [Two changes](control/panel.json) · [Three changes](panel.json) · [Turn code](../tap-response/turn.patch) · [Score code](counter.patch)

I ran the new notebook from the start on all four games where it changed a command. In FLOATER the first different command came 58 seconds in. The score stayed at 139. In the other three, the new notebook reproduced every picture and command from the earlier successful run. The four live games produced 4,784 pictures, 1,196 decisions and 1,192 delivery receipts. The slowest live reply took 25.912 ms against a 200 ms limit. [Regrade the runs](live.py) · [Camera archives](recordings/) · [Scores, first differences and times](live.json)

### Where the timer still wins

FROOOOG and MONJUM both say to release Space to jump. Both players started with short taps. When SDCP tried a 0.4-second hold on its next attempt, the timer kept tapping for 0.1 seconds. In FROOOOG their first 106 pictures matched. In MONJUM they matched for 307 pictures. The timer went on to beat SDCP 29–8 in MONJUM. [FROOOOG timing choices](../score-feedback/repeat.json) · [MONJUM timing choices](../score-feedback/games/monjum/replay.json)

In FLOATER, the timer requested its second tap at 0.6 seconds. SDCP waited until 1.2 seconds. The first different picture appeared at 0.9 seconds. The timer reached 145 points in 6.9 seconds. SDCP reached 139 in 18.4 seconds. [Timer and original player](../score-feedback/games/floater/result.json) · [New run](recordings/floater/capture.json)

## Kaggle check

Kaggle ran this notebook privately on CPU with networking off. The download matched all 36 cells. All 34 Python files matched byte for byte and Kaggle built all eight native helpers. The uploaded notebook took 727,944 of 1,048,576 bytes. [Private run](returned/hosted.json) · [File hashes](returned/files.json) · [Upload](serialization.json)

I replayed the download locally. It matched **21,021 decisions** across the twelve games, 114 older recordings and the puzzles. Its slowest reply took 10.816 ms on the twelve games and 70.317 ms on the older recordings. I kept the ranked entry open. [Verification](qualified.json) · [Twelve games](returned/panel.json) · [Older recordings](returned/familiar.json) · [Timings](familiar-times.json) · [Puzzles](returned/retention.json)

The release passed 1,112 installed tests, 230 regression tests and 752 focused checks. It matched 6,109 earlier decisions and all 596 starter turns. Two earlier runs stopped on missing test images and a native helper. I restored the images from a matching archive, compiled the helpers in an isolated install and reran the suite. [Local checks](qualification.json) · [Installed suite](tests.json) · [Regressions](regressions.json) · [Earlier streams](history.json) · [Starters](stock-comparison.json)

Two weaknesses carry over from revision 29. The player matched 78 of 96 instruction variants. Recompressing the same pictures changed six of 648 decisions across two of 54 openings. [Instructions](audit.json) · [JPEG checks](stability.json)

The games and crisp-game-lib are by ABA Games. [Source and eligibility](../one-key/README.md) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

## Rebuild both players

Use Python 3.12 with the organizer's practice SDK. Follow [revision 29](../score-feedback/README.md#reproduce-the-rematches) through the first shell block. Keep the same shell and absolute paths for `OUT`, `SOURCE`, `KIT`, `CACHE` and `R29`. Start in this folder.

```sh
set -e
PAIR="$OUT/two-changes"
BUILD="$OUT/r30"
R30="$BUILD/sdcp-contest.ipynb"
PIN="509ec73c2fb7e0d3987edc45656b1960cc16c8e6921b416e806f178ab83ae0e1"
cat ../tap-response/turn.patch counter.patch > "$OUT/pair.patch"
cat "$OUT/pair.patch" movement.patch > "$OUT/combined.patch"
python -I -B ../tap-response/build.py "$R29" "$SOURCE" "$KIT" ../.. "$PAIR" --patch "$OUT/pair.patch"
python -I -B ../tap-response/build.py "$R29" "$SOURCE" "$KIT" ../.. "$BUILD" --patch "$OUT/combined.patch"
cmp control/build.json "$PAIR/build.json"
cmp build.json "$BUILD/build.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$BUILD" "$R29" > "$OUT/restore30.json"
cmp restore.json "$OUT/restore30.json"
python -I -B test_movement.py "$PAIR/modules" "$KIT" ../.. --control > "$OUT/control30.json"
cmp control/movement-tests.json "$OUT/control30.json"
python -I -B test_movement.py "$BUILD/modules" "$KIT" ../.. > "$OUT/movement30.json"
cmp movement-tests.json "$OUT/movement30.json"
python -I -B ../tap-response/test_turn.py "$BUILD/modules" "$KIT" ../.. > "$OUT/turn30.json"
cmp turn-tests.json "$OUT/turn30.json"
python -I -B ../rising-score/test_rising.py "$BUILD/modules" "$KIT" ../.. > "$OUT/rising30.json"
cmp rising-tests.json "$OUT/rising30.json"
python -I -B ../score-feedback/stability.py "$BUILD/modules" "$KIT" .. --successor "$PIN" > "$OUT/stability30.json"
cmp stability.json "$OUT/stability30.json"
```

## Replay the comparison

Each replay starts the SDK server for the supplied notebook. It checks the request bytes, all four pictures, action, delivery history and independent score. The `--reference` option checks both the measured and recorded reply times against 200 ms, then uses the original timings for the byte comparison. Omit that option to save your own times.

```sh
python -I -B replay.py ../.. "$KIT" "$SOURCE" "$CACHE" "$PAIR" recordings --variant control --reference control/panel.json > "$OUT/two.json"
cmp control/panel.json "$OUT/two.json"
python -I -B replay.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" recordings --variant movement --reference panel.json > "$OUT/three.json"
cmp panel.json "$OUT/three.json"
python -I -B live.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" panel.json recordings recordings > "$OUT/live30.json"
cmp live.json "$OUT/live30.json"
python -I -B qualify.py ../.. . control > "$OUT/local30.json"
cmp qualification.json "$OUT/local30.json"
```

To play the four games from the beginning, use the [pinned practice browser](../one-key/README.md#rebuild-and-replay) and fresh output directories. The check compares all pictures and actions. Request hashes include the measured delivery times, which vary between runs.

```sh
python -I -B live.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" panel.json recordings "$OUT/new-runs" --scratch "$OUT/cameras" > "$OUT/new-results.json"
```

## Verify the download

Kaggle stores each cell's text in one string. The following step re-creates the downloaded bytes from the public build and checks both notebook hashes against the private run. The puzzle check uses the SDK server. Its elapsed times vary.

```sh
mkdir -p "$OUT/download30"
BOOK="$OUT/download30/returned.ipynb"
cp returned/hosted.json "$OUT/download30/hosted.json"
python -I -B - "$R30" returned/hosted.json "$BOOK" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import sys

original, receipt, output = map(Path, sys.argv[1:])
source = original.read_bytes()
hosted = json.loads(receipt.read_bytes())
assert sha256(source).hexdigest() == hosted["release_notebook"]
book = json.loads(source)
for cell in book["cells"]:
    cell["source"] = "".join(cell["source"])
copy = json.dumps(book, separators=(",", ":"), ensure_ascii=False).encode()
assert sha256(copy).hexdigest() == hosted["returned_sha256"]
output.write_bytes(copy)
PY
python -I -B replay.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" recordings --variant movement --returned "$BOOK" --reference returned/panel.json > "$OUT/download-panel.json"
cmp returned/panel.json "$OUT/download-panel.json"
python -I -B ../../visible-controls/retention.py ../.. "$KIT" "$BOOK" "$OUT/puzzles30.json"
python -I -B qualify.py ../.. . control --returned returned > "$OUT/checked30.json"
cmp qualified.json "$OUT/checked30.json"
```

Set `R19`, `R24`, `R25` and `R26` to the [earlier notebooks](../board-openings/README.md#reproduce-the-comparison) to replay all 114 older recordings. Run these checks one at a time.

```sh
python -I -B ../score-feedback/familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$R30" --successor "$PIN" --release-only > "$OUT/older30.json"
cmp familiar.json "$OUT/older30.json"
python -I -B ../score-feedback/familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$BOOK" --successor "$PIN" > "$OUT/older-download30.json"
cmp returned/familiar.json "$OUT/older-download30.json"
```
