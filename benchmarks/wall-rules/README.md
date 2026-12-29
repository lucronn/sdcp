# A crate can move without going through a wall

I gave the player I entered in Kaggle a warehouse puzzle. The instructions said crates couldn’t be pushed through walls. It took that as a ban on pushing crates. It spent all 20 seconds at the title screen.

I fixed how it reads that sentence. The new player took **14 seconds** to park all seven crates. One started on target. The other six took 34 moves, including 12 pushes.

[Watch the 38-second comparison](https://lucronn.github.io/sdcp/#replay-b9c3d5ed12d9c8bf) · [Results](results.json) · [Plan](intro.md) · [Registered pairs](registration.md) · [Issue #396](https://github.com/lucronn/sdcp/issues/396)

## Same puzzle, different instructions

| Wording | #389 wins | Crate fix wins |
| --- | ---: | ---: |
| Original | 0/1 | 1/1 |
| Earlier rewrites | 6/10 | 10/10 |
| Written after the freeze | 0/4 | 3/4 |
| **All versions** | **6/15** | **14/15** |

I froze both players before two independent coding agents each wrote two [new versions](new.json). Two have identical goal text and different controls. I kept all four as [registered](https://github.com/lucronn/sdcp/issues/396#issuecomment-8177614776). The bar was the original, eight of the eleven earlier versions including the original, three of four new versions and every previous win. The player cleared it. All 15 pairs use the same board. I’m keeping [#389](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083) as my Kaggle entry.

I changed how the player splits instructions into clauses. It can recognize a rule against pulling or passing through an obstacle. It still needs a delivery objective, compatible controls and a clear route on screen. I checked real push bans, contradictory controls, obstructed moves, incomplete pictures and keys or buttons still held. [Patch](constraints.patch) · [Cases](test_limits.py) · [Results](limits.json)

**The miss** was the fourth new version. Both players waited at the title. The new reader expects the obstacle to have a name. I replayed the first request and replaced “one another” with “other crates.” It pressed Space. Adding “Never push crates” made it wait again. The fourth version counts as a loss.

**The cost** was 6.6 seconds on two rewrites. On `goal3` and `goal6`, #389 sent 33 inputs per game while a previous one was active. It won both in 7.4 seconds. The new player waited for release every time. All 14 wins took 14 seconds. On `numbers2` the old player managed to start, then stood still.

## What I verified

I alternated which player went first, using the same 960 × 800 game at 20 frames per second, with seed 3514915120. The two sides saw identical pictures through the first differing request or key delivery. I checked each move against the pictures and required a legal final push and the visible win message. The longest live response was **77.2 ms** for #389 and **36.3 ms** for the new player. All 2,970 responses arrived within 200 ms. The checks covered 11,880 pictures and 2,940 receipts. [Settings](freeze.json) · [Grader](verify.py) · [Game credits](../crate-pushing/licenses/Sokoban.txt)

I rebuilt the player on the [firing fix](../target-roles/followup/build.json). Only the crate module changed. Each player reproduced its own 1,485 decisions from the archived requests. The firing fix also reproduced all 1,485 decisions from #389 on those same inputs. [Build](build.json) · [Imports](imports.json) · [#389 replay](parent-replay.json) · [Firing fix replay](pilot-replay.json) · [Crate fix replay](trial-replay.json)

All [1,112 installed tests](tests.json) and [230 regression tests](regressions.json) passed. I reproduced [6,109 decisions from 41 earlier wins](history.json), [447 puzzle decisions](retention.json) and [596 controls and pictures in four starter games](stock-comparison.json).

The wider opening test checks whether the player repeats up to 40 historical actions exactly. Both players matched 14/16 original openings, 42/48 rearrangements and 13/32 independent rewrites. Only the warehouse responses changed. On the original instructions, #389 first differed at frame 4 when it skipped the start. The new player first differed at frame 16 when it waited for a key to come up. The full games show what happened after that wait. [#389 openings](parent-audit.json) · [New openings](trial-audit.json)

## Reproduce the results

Use this directory in the full checkout. I used Python 3.12.11, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the practice runs directory, or set `KIT` directly to the GGA 1.3 practice kit. Grading uses the [camera archive](cameras.tar.xz), the SDK and the [earlier referee](../rewritten-objectives/compare.py). Rendering uses the included fonts and FFmpeg with libx264.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
pin=7562eb33907a549526c8cacc70a7f5f065714f326819dbd4ff93ae55cd6cc36f
cp freeze.json "$out/"
tar -xf cameras.tar.xz -C "$out"
python -I -B verify.py grade "$out" .. "$KIT" "$out/results.json" --freeze "$pin"
cmp results.json "$out/results.json"
python -I -B film.py "$out" .. ../../site/fonts "$out/warehouse.mp4"
```

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) and `PILOT` to the **followup** notebook produced at the end of [#395](../target-roles/README.md#rebuild-and-replay). The [registration](freeze.json) pins all three notebooks. Replaying also requires a native compiler. Compare the action and request hashes and counts. Elapsed times and binary hashes for the eight locally compiled helpers vary across builds.

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PILOT" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_limits.py .. "$KIT" "$out/trial" "$out/limits.json"
cmp limits.json "$out/limits.json"
replay() {
    python -I -B verify.py replay "$out" .. "$KIT" "$out/$1-replay.json" --freeze "$pin" --role "$1" --book "$2"
}
replay parent "$PARENT"
replay pilot "$PILOT"
replay trial "$book"
```

To isolate the last miss, I replayed the first request three times with the same pictures and controls. I tried the recorded wording, named the obstacle explicitly, then added a genuine ban. The replies were skip, Space and skip. This checks one decision after the experiment.

```sh
python -I -B - "$out" "$KIT" <<'PY'
from functools import partial
from pathlib import Path
from runpy import run_path
import sys

root = Path(sys.argv[1])
sys.path[:0] = [str(root / "trial/modules"), sys.argv[2]]
from agent import Agent
from gga.protocol import Observation, ToolSpec, validate
from kaggle_evaluation.core.relay import Client

reader = run_path("../unfamiliar-paddle/camera_replay.py")["camera_turns"]
turns = reader(root / "pairs/unseen4-trial", 99, partial(Client.serialize_request, None))
row, _, packet, tools, _ = next(turns)
assert row["frame"] == 4 and row["tool"] == "skip"
respond = run_path("test_limits.py", init_globals=globals())["response"]
text = packet["info"]["description"]
named = text.replace("one another", "other crates")
assert named != text
for goal in (text, named, named + " Never push crates."):
    print(respond((packet, tools, None), packet["info"]["controls"], goal))
PY
```

### Earlier games

The [regression driver](../target-roles/regressions.py) uses the archived cameras from [visible controls](../visible-controls/). The [starter comparison](stock-comparison.json) uses the [original practice procedure](../unfamiliar-game-coverage/verify_stock.py).

```sh
mkdir "$out/archive"
for group in known fresh
do
    dest="$out/archive/$group"
    python -I -B ../visible-controls/prepare.py "$group" .. ../visible-controls/build.json "$dest"
    python -I -B "$dest/archive.py" unpack "../visible-controls/$group/cameras" "$dest"
done
python -I -B ../target-roles/regressions.py .. "$out/trial/modules" "$KIT" "$out/archive" "$out/regressions.json"
python -I -B ../visible-controls/retention.py .. "$KIT" "$book" "$out/retention.json"
python -I -B ../target-roles/history.py .. "$KIT" "$book" "$out/history.json"
python -I -B ../combined-briefs/audit.py .. "$KIT" "$PARENT" "$out/parent-audit.json" --fresh ../number-instructions/independent.json
python -I -B ../combined-briefs/audit.py .. "$KIT" "$book" "$out/trial-audit.json" --fresh ../number-instructions/independent.json
```

### Run new browser pairs

This step needs the [original offline game and practice recorder](../board-starts/). The first command rebuilds the 15 kits. The last runs 30 games. Browser timing can vary between runs. Use the archived requests above for an exact replay.

```sh
python -I -B play.py freeze "$RUNS" .. "$PARENT" "$PILOT" "$book" "$out/live"
cmp freeze.json "$out/live/freeze.json"
python -I -B play.py play "$RUNS" .. "$PARENT" "$PILOT" "$book" "$out/live" --freeze "$pin"
python -I -B verify.py grade "$out/live" .. "$KIT" "$out/live/results.json" --freeze "$pin"
```
