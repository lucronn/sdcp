# Four frames ahead

SDCP went from **23 to 39 points out of 48** on six familiar practice games. It earned all eight available points in each of the two games where the previous player got stuck. Both versions tied on the other four. The contest leaderboard uses its own games and scoring.

[Watch the 80-second replay](../../../media/practice-demos/paired-motion/four-frames-ahead.mp4) · [Check the measurements](summary.json) · [Read the rules posted before play](https://github.com/lucronn/sdcp/issues/399#issuecomment-8193932305)

| Game | Ranked notebook #389 | Revision 19 | Revision 20 |
| --- | ---: | ---: | ---: |
| Drift Buoys | 0 | 0 | 8 |
| Parcel Pop | 0 | 0 | 8 |
| Saffron Sprint | 0 | 8 | 8 |
| Orchard Four | 0 | 6 | 6 |
| Tide Stones | 0 | 8 | 8 |
| Copper Range | 0 | 1 | 1 |
| **Total** | **0** | **23** | **39** |

## What changed on screen

Revision 19 started Drift Buoys and Parcel Pop, then sent 148 skips in each game. I replayed those recordings up to the first different input, then ran revision 20 through all six games. [Previous recordings](../caption/fresh/results.json) · [First different inputs](development/prefix.json) · [New recordings](rematch/results.json)

**Drift Buoys.** The controls say “moving red targets” and the goal says “moving red buoys.” SDCP now checks that the color and motion identify one group. It also has to avoid green. In four pictures, the first color check found 2, 3, 3 and 2 green objects. A wider range found three every time. The player checks that the wider detections still cover every original one and that each moving obstacle has one consistent path.

The red buoy's center moved from roughly 517 to 513 to 510 to 506 pixels across the screen. The game applies a click four frames later, so SDCP picked 492. The reply took 16.98 ms. On the 20 Hz game clock, the player chose at 0.80 seconds, the click took effect at 1.00 and the score rose at 1.15. That makes 350 ms from the choice to a visible point. [Positions, click and timing](motion.json) · [Camera archive](rematch/cameras/aim.tar.xz)

**Parcel Pop.** “The ball and square move after every delivery” describes what happens after scoring. The instruction to drag the ball onto the square sets the direction. SDCP checks that both objects appear at the same positions in two views and that the start key has been released. It dragged from (158, 238) to (464, 193). The first point appeared at 1.75 seconds. With the ball and square in new positions, the second arrived at 3.15 seconds. [Gesture checks](test_pairing.py) · [Camera archive](rematch/cameras/drag.tar.xz)

The player receives the brief, JPEGs, control state and action receipts from the practice SDK. The judge checks the score lights against accepted inputs independently. The replay adds narration, magnification, labels and markers using the [measured positions and recorded actions](motion.py).

## Same six games

I reused the two earlier recordings for each game, including the exact SDK requests and replies. The third recording is a new 30-second run of revision 20. All 2,682 replies matched in replay across 10,728 camera samples and 2,664 action receipts. The slowest live reply took 126.677 ms against a 200 ms limit.

The published thresholds were points in all six games, at least two separate deliveries and two hits, at least 31/48 overall and zero losses to revision 19. All passed. Copper Range still accounts for seven of the nine missing points. [Registration](rematch/registration.json) · [Score controls](rematch/controls.json) · [#389](rematch/ranked-replay.json) · [Revision 19](rematch/reference-replay.json) · [Revision 20](rematch/trial-replay.json)

## New layouts with the same two gestures

I froze both notebooks and the [generator](challenge.py) before using the [GitHub comment ID](https://github.com/lucronn/sdcp/issues/399#issuecomment-8193932305) as the random seed. Three screen sizes and eight ordered color pairs gave 24 layouts. Each has four related variations per gesture, each paired with a case where acting would be wrong. These cases test variations of the two skills. The six-game score above counts only the actual game recordings.

| Gesture | Revision 19 | Revision 20 | Gain | Skips before and after |
| --- | ---: | ---: | ---: | ---: |
| Drag | 24/96 (25%) | 96/96 (100%) | +72 | 72 to 0 |
| Click | 33/96 (34.4%) | 96/96 (100%) | +63 | 63 to 0 |

Both players withheld all 96 disallowed drags and 96 disallowed clicks. Both recorded zero wrong moves, unsafe actions and late replies on this seed. The slowest decisions were 62.32 and 69.24 ms respectively. Revision 20 cleared the required improvement and 80% minimum on each skill.

The drag must start and finish within three pixels of the correct centers. The click must stay on the moving target through release and clear of all hazards. The grader checks the geometry independently of the player. [Previous cases](seed-reference.json) · [Current cases](seed-current.json) · [Verification code](verify.py)

## How I checked the build

Only [the instruction reader and target tracker](pairing.patch) changed. Two independent builds and the installed builder produced the same 727,309-byte notebook. The serialized payload used 706,956 bytes. The 34 module files matched after a clean restore and after overwriting 34 stale copies. [Build](build.json) · [Restore](restore.json) · [Serialization](serialization.json)

I ran 1,112 installed tests, 230 regressions and 667 focused checks. The [13 new checks](test_pairing.py) include reversed wording, ambiguous subjects, a drag still in progress, a disappearing obstacle and a shot that would cross a forbidden target. All 6,109 decisions in 41 older recordings matched, along with 447 puzzle moves and 596 turns on the four starter games. [Installed tests](tests.json) · [Regressions](regressions.json) · [Focused checks](pairing-tests.json) · [History](history.json) · [Puzzles](retention.json) · [Starter games](stock-comparison.json)

The player retained all 417 correct starts from 456 earlier prompts and withheld the input on all 456 negative cases. It still handled 78 of 96 full opening traces. It recognized 54 original launch screens and 642 of their 648 JPEG variants. On the earlier gesture tests, it kept 117 of 126 accurate deliveries, all 18 original hits and 34 of 72 reworded hits. It avoided the 504 disallowed drags and 72 disallowed shots. [Opening audit](audit.json) · [JPEGs](jpeg.json) · [Drags](transfer.json) · [Shots](aim-transfer.json)

During a disk scan, one delivery test took 225.83 ms and one generated development case took 257.39 ms. Both exceeded the 200 ms limit. I ran the same delivery tests twice in isolation and repeated the development cases with the same seed. Both reruns of the test suite and the repeated development cases passed. I stopped the first history replay when disk space ran low. For the complete run I kept the temporary JPEGs in memory and checked their SHA-256 hashes on every read. [First test](timing/intent-delivery-tests.json) · [Repeat](intent-delivery-tests.json) · [Confirmation](timing/confirmation.json) · [First development run](timing/development.json) · [Development replay](development/current.json)

## Reproduce the comparison

Run from this folder. The receipt check needs Python 3.12 and Pillow. It recomputes the counts, checks the player hashes, reads the recorded gestures from the camera archives and checks the reported hits and drops against the generated layouts.

```sh
python -I -B verify.py | cmp summary.json -
```

For a full replay use the [original environment](../README.md#rebuild-and-replay). Set `RUNS` to the practice runs directory, `RANKED` to the #389 notebook and `PARENT` to the #397 notebook. Install IPython for the module restore check. This block writes into a fresh directory and prints its path. Runtime measurements and native binaries vary by machine.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
echo "$out"
lab="$out/rematch"
pin=93d4cdf2b4c91b8c0764c3e2190df45d118af3535ac399b80f59ac073a6190fd
seed=8193932305
previous="$out/previous/sdcp-contest.ipynb"
current="$out/current/sdcp-contest.ipynb"
python -I -B ../caption/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
cmp ../caption/build.json "$out/previous/build.json"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$previous" > "$out/restore.json"
cmp restore.json "$out/restore.json"

python -I -B ../caption/prepare.py new ../.. ../caption/build.json "$out/original"
python -I -B "$out/original/archive.py" unpack ../caption/fresh/cameras "$out/original"
cp ../caption/fresh/registration.json ../caption/fresh/results.json "$out/original/"
python -I -B test_pairing.py "$out/current/modules" "$KIT" "$out/original" "$out/pairing-tests.json"
cmp pairing-tests.json "$out/pairing-tests.json"

python -I -B prepare.py ../.. build.json "$lab"
python -I -B "$lab/archive.py" unpack rematch/cameras "$lab"
cp rematch/registration.json "$lab/"
python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
cmp rematch/controls.json "$lab/controls.json"
python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
cmp rematch/results.json "$lab/results.json"
replay() {
    python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$2" "$lab/$1-replay.json" --registration "$pin"
    python -I -B - "rematch/$1-replay.json" "$lab/$1-replay.json" <<'PY'
import json, sys
from pathlib import Path
before, after = (json.loads(Path(path).read_bytes()) for path in sys.argv[1:])
for report in (before, after):
    report.pop("native")
assert before == after
PY
}
replay ranked "$RANKED"
replay reference "$previous"
replay trial "$current"
python -I -B motion.py "$out/current/modules" "$lab" "$KIT" ../ground/test_board.py > "$out/motion.json"
cmp motion.json "$out/motion.json"

python -I -B challenge.py ../.. "$KIT" "$previous" "$out/seed-reference.json" --seed "$seed"
python -I -B challenge.py ../.. "$KIT" "$current" "$out/seed-current.json" --seed "$seed"
python -I -B - "$out" "$seed" <<'PY'
import json, sys
from pathlib import Path
from runpy import run_path
root = Path(sys.argv[1])
papers = [root / ("seed-" + role + ".json") for role in ("reference", "current")]
runs = [json.loads(path.read_bytes()) for path in papers]
report = run_path("verify.py")["transfer"](*runs, Path("challenge.py"), int(sys.argv[2]))
print(report)
for path in papers:
    def untimed(row):
        row.pop("ms", None)
        return row
    assert json.loads(path.read_bytes(), object_hook=untimed) == json.loads(
        Path(path.name).read_bytes(), object_hook=untimed)
PY
)
```
