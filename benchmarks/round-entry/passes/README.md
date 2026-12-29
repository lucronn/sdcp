# Twelve moves left

**SDCP played 18 moves and stopped with 12 legal moves left.** Black trailed 13–26. I set the bar at 23 moves and a finished game. I missed both.

[Watch the slow comparison](../../../media/practice-demos/marked-reply/one-disc-left.mp4) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8197027560) · [Results](summary.json) · [Code change](passes.patch)

## How a pass works

At 16.95 seconds in Tide Stones, the orange dot covers the center of the black disc in the top left. White has no move. Black has fourteen. Revision 22 sat there for the next 28 seconds waiting for White.

I added a check for the last move. First the game has to accept Black's click on time. Then SDCP looks around the dot, checks that the new disc is in the right place and checks every disc the move should have flipped. Once the whole position matches, it works out who can play. It gets another turn only if White has to pass.

Both players saw the same first 340 pictures and gave the same first 84 responses. At 17 seconds the old player waited. The new one clicked the right edge. The game accepted the click at 17.2 seconds and the new disc appeared at 17.35 seconds. [Recorded turns](full/results.json) · [Board checks](../marked/whole.py) · [Comparison code](match.py)

| Same 45-second game | Original | Recognize White's move | Also recognize a pass |
|---|---:|---:|---:|
| Black moves | 11 | 17 | 18 |
| Black discs | 1 | 12 | 13 |
| White discs | 25 | 25 | 26 |
| Last change | 11.60 s | 16.95 s | 18.00 s |
| Game complete | No | No | No |
| Longest reply | 55.5 ms | 63.4 ms | 50.9 ms |

## Where it stopped

At 17.40 seconds all 16 samples around the dot looked dark enough to be a black disc. I also required each pixel to differ from the board by at least 58 levels in one color channel. One only differed by 49. SDCP dropped the position. When White replied, SDCP had lost the board it needed to check that move. It waited for the final 27 seconds.

[Player samples](last-move.json) · [Reproduce the measurement](last_move.py) · [The 11-move and 17-move games](../marked/README.md)

## Would it do it again?

I used the registration comment number as the random seed for 24 forced passes. **Revision 22 played 0/24. Revision 23 played 23/24.** It played 11 of 12 turns as Black and all 12 as White. In case three it waited with 18 legal moves available.

Neither version made an illegal move. Both held back on all 96 controls with a damaged picture, a missing piece, an incorrect flip or a refused click.

[Previous player](previous-cases.json) · [Current player](current-cases.json) · [Test generator](exercise.py)

## Six short games

Both revisions scored **41/48** on the same six 30-second local games. In the shorter Tide Stones game, SDCP made 18 moves. The practice score stops counting at eight. The slowest of the 894 new responses took 70.475 ms. These are familiar practice games.

| Game | Revision 22 | Revision 23 |
|---|---:|---:|
| Saffron Sprint | 8 | 8 |
| Parcel Pop | 8 | 8 |
| Drift Buoys | 8 | 8 |
| Orchard Four | 8 | 8 |
| Tide Stones | 8 | 8 |
| Copper Range | 1 | 1 |

[Short games](rematch/results.json) · [Short-game boards](boards.json) · [Earlier missed deadlines](../marked/first-clock-check.json)

## Verification

The two builds matched. I installed all 34 modules into clean and stale directories. The upload took 709,620 bytes. The package passed 1,112 tests, 230 regressions and 697 focused checks. Replays matched 6,109 earlier actions, 447 puzzle decisions and 596 turns in four starter games.

One drag test took 254.61 ms while other checks ran on this Mac. It missed the 200 ms limit. I saved the [original failure and both isolated repeats](development-timing.json). Both repeats passed.

One sliding puzzle response took 502.24 ms. In two more runs, the 3,230 instruction checks produced identical decisions and peaked at 76.53 and 64.42 ms. The slowest replay of an earlier action took 26.73 ms. [First run](audit-first.json) · [Second](audit.json) · [Third](audit-confirm.json) · [Earlier actions](history.json)

The camera archive reuses 4,468 files and adds 13. It takes 613,447 bytes including the index. Full compressed copies took 20,662,840 bytes. I restored all 4,637 files, scored the comparisons again and reproduced all 3,130 responses. [Archive index](cameras/index.json)

## Rebuild and replay

Run this from the `passes` directory with Python 3.12, Pillow and Git. It checks the hashes and action receipts, restores the disc pictures from both recording windows and reads every visible board again.

```sh
python -I -B verify.py | cmp summary.json -
```

The full replay also needs the [original environment](../README.md#rebuild-and-replay) and IPython. Set `RUNS` to the practice runs directory, `RANKED` to the #389 notebook and `PARENT` to the #397 notebook. These commands write into a temporary directory and print its location. The compiled helper hashes can vary across machines. The comparison checks the actions, exact input images and acknowledgments.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
echo "$out"
lab="$out/rematch"
pin=b7b4f45fc4fc15e759e5d9114239b6aa48b615433f8c20cf417e242de8676554
long=74cd549ae0708540b3a9c33ad6f84d142a7aa58e8afd213fb296fceed97b5a27
seed=8197027560
previous="$out/previous/sdcp-contest.ipynb"
current="$out/current/sdcp-contest.ipynb"
python -I -B ../marked/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
cmp ../marked/build.json "$out/previous/build.json"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$previous" > "$out/restore.json"
cmp restore.json "$out/restore.json"

python -I -B prepare.py ../.. build.json "$lab"
python -I -B ../marked/cameras.py restore ../.. . "$out"
cp rematch/registration.json "$lab/"
cp full/plan.json "$out/full/"
python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/controls.json" --controls
cmp rematch/controls.json "$lab/controls.json"
python -I -B "$lab/test_circuit.py" "$lab" ../.. "$KIT"
python -I -B "$lab/grade.py" "$lab" ../.. "$KIT" "$lab/results.json" --registration "$pin"
cmp rematch/results.json "$lab/results.json"
python -I -B match.py grade "$lab" ../.. "$KIT" "$out/full" --pin "$long"
cmp full/results.json "$out/full/results.json"

mkdir -p "$out/old/pairs"
ln -s "$out/full/pairs/discs-reference" "$out/old/pairs/discs-trial"
cp ../marked/full/results.json "$out/old/"
python -I -B exercise.py tests ../.. "$KIT" "$current" "$out/pass-tests.json" --lab "$out/old"
cmp pass-tests.json "$out/pass-tests.json"

compare_reports() {
    python -I -B - "$1" "$2" <<'PY'
from pathlib import Path
import json
import sys
a, b = [json.loads(Path(path).read_bytes()) for path in sys.argv[1:]]
for report in (a, b):
    assert len(report.pop("native")) == 8
assert a == b
PY
}

short_replay() {
    python -I -B "$lab/replay.py" "$lab" ../.. "$KIT" "$2" "$lab/$1-replay.json" --registration "$pin"
    compare_reports "rematch/$1-replay.json" "$lab/$1-replay.json"
}

long_replay() {
    python -I -B exercise.py positions ../.. "$KIT" "$2" "$out/$3-cases.json" --seed "$seed"
    compare_reports "$3-cases.json" "$out/$3-cases.json"
    python -I -B ../marked/exercise.py replay ../.. "$KIT" "$2" "$out/full/$1-replay.json" --lab "$out/full"
    compare_reports "full/$1-replay.json" "$out/full/$1-replay.json"
}

python -I -B ../marked/exercise.py positions ../.. "$KIT" "$current" "$out/retained.json" --seed 8196209374
compare_reports marked-retained.json "$out/retained.json"
short_replay ranked "$RANKED"
short_replay reference "$previous"
short_replay trial "$current"
long_replay reference "$previous" previous
long_replay trial "$current" current
)
```
