# Eight more pixels

At 18 seconds the earlier player stopped at 13–26. The new one tied the game in a single move, then won 61–3. My practice test gave both players 8/8. It stops counting after eight legal moves.

[Watch the narrated comparison](../../../media/practice-demos/eight-more-pixels/one-pixel.mp4) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8198104204) · [Measurements](summary.json) · [Reader change](contrast.patch)

## One move in slow motion

Both players saw the same 360 camera frames and gave the same first 89 replies. At 17.40 seconds an orange dot covered the center of a newly placed black disc. The old reader checked 16 pixels around it. One looked too much like the board, so SDCP lost the position it needed to check White’s next move.

I added a second check when just one pixel is weak. SDCP reads eight other locations on the same picture. Each must look like the disc and differ from both the board and the dot. Here the weak pixel differed from the board by 49 levels in its most distinct color channel. The cutoff was 58. The weakest of the eight extra samples measured 76.

The piece has to be in the right square with all the right flips. For its own move, SDCP also checks that the game accepted the click on time. It waits if the picture conflicts with the move, two samples are weak or the board is too small to keep the extra samples separate. [Original samples](../passes/last-move.json) · [Eight new samples](pixels.json) · [Negative tests](test_samples.py)

| Game time | What happened |
|---|---|
| 17.00 s | Both players chose the same square on the right edge. |
| 17.20 s | The game acknowledged the click. |
| 17.35 s | The disc appeared and flipped a white piece. |
| 18.00 s | White placed a disc and flipped one back. The earlier player waited. The new one clicked the second square in the third row. |
| 18.20 s | The game acknowledged that click. |
| 18.35 s | Six discs flipped to black. The score was 20–20. |
| 29.95 s | Black filled the last square and won 61–3. Neither side could move. |

At the move that tied the game SDCP had twelve legal choices. The reply took **46.743 ms**. Both versions use the same search. On replay, it looked nine moves ahead across both sides and visited 450,000 positions, including repeats. [Search counters and predicted flips](sample-tests.json) · [Recorded moves and confirmations](full/results.json) · [Independent board referee](../marked/whole.py)

## Can it finish other games?

I froze both players, the rules and the tests before drawing the games. The [registration comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8198104204) supplied the seed, **8198104204**. Each pair got its own sequence of random choices. I varied the board size and location, surface and marker colors, JPEG quality and the player’s side. The opponent picked uniformly from legal moves. The notebook’s disc controller received the picture and the result of its previous action.

| 16 paired games | Revision 23 | Revision 24 |
|---|---:|---:|
| Finished and won | 13 | 14 |
| Stalled | 3 | 2 |
| Legal moves by SDCP | 463 | 512 |
| Illegal moves | 0 | 0 |

The new reader kept all 13 earlier wins. In game 1 it recovered from the old stall and won 58–6. It lasted longer in games 7 and 16 but still stalled while leading 24–22 and 46–6. I only counted wins where neither side had a move left.

Both misses happened on 32-pixel squares. In game 7 three pixels on a dark disc were too strongly tinted to pass the color check. In game 16 two failed that check. The reader needs 15 of the first 16 before it checks eight more. [Replay measurements](pixels.py) · [Missed samples](summary.json)

[Player and referee](games.py) · [Scoring](scores.py) · [Earlier games](previous-games.json) · [New games](current-games.json)

In another test I waited for positions where the opponent had to pass. Both versions played all **24/24** turns and made zero clicks on 96 controls with damage, a missing disc, an incorrect flip or a refused click. Replaying the previous 24 cases separately took the reader from 23 to 24 correct. [Earlier responses](previous-cases.json) · [New responses](current-cases.json) · [Previous test set](pass-retained.json)

## The score that stayed put

Each of the six local practice games awards up to eight points. Both versions scored **41/48**. Both had eight points in Tide Stones before the move in the video.

| 30-second game | Revision 23 | Revision 24 |
|---|---:|---:|
| Saffron Sprint | 8 | 8 |
| Parcel Pop | 8 | 8 |
| Drift Buoys | 8 | 8 |
| Orchard Four | 8 | 8 |
| Tide Stones | 8 | 8 |
| Copper Range | 1 | 1 |

The 30-second camera ended at 29.80 seconds with Black ahead 57–6. The game had accepted the last click. The new disc first appeared at 29.95 seconds in the 45-second recording. I counted the win in the longer recording. [Short games](rematch/results.json) · [Board histories](boards.json) · [Extended match](full/results.json)

## Rebuild checks

Two builds produced identical notebooks. I checked 34 modules in a clean directory and over stale files. The serialized upload measured 710,036 bytes. The package passed 1,112 tests, 230 regression checks and 707 focused checks. All 6,109 historical responses, 447 puzzle decisions and 596 starter-game turns matched. [Package](build.json) · [Tests](tests.json) · [History](history.json) · [Starter games](stock-comparison.json)

The slowest of 894 new short-game responses took 81.246 ms. The slowest of 224 in the longer game took 58.844 ms. Both were inside the 200 ms limit. I recovered 4,690 files byte for byte, scored all games again and reproduced all 3,130 responses across the recorded players. The archive reuses 4,496 pictures and adds 38. It takes 886,828 bytes including the index, down from 21,220,440 bytes for complete compressed recordings. [Camera index](cameras/index.json) · [Regrade the recordings](verify.py)

## Rebuild and replay

From this folder, use Python 3.12, Git and Pillow 13.0.0. The verifier checks the action receipts, restores the disc camera, follows every board change and regenerates the JPEGs used by the independent referee. The JPEG encoder has to reproduce the recorded bytes.

```sh
python -I -B verify.py | cmp summary.json -
```

The full replay also uses IPython and the [original practice environment](../README.md#rebuild-and-replay). Set `RUNS` to the practice runs folder, `RANKED` to the #389 notebook and `PARENT` to the #397 notebook. The commands below print the location of the new temporary folder. They check both notebooks, the restored games, all decisions, the generated games and both sets of forced passes. Native libraries can have different hashes across machines, so the comparison checks that all eight built and compares every other field.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
out=$(mktemp -d)
echo "$out"
lab="$out/rematch"
pin=1f75ddac575aa168c881094bd5fbb0e9b0959f72df3ea0d3a73b7b232a6d6cf6
long=9005e82838dadb3fd840d3bc230ca3b2792900535e06f1fabc61d98d54a19c54
seed=8198104204
previous="$out/previous/sdcp-contest.ipynb"
current="$out/current/sdcp-contest.ipynb"
python -I -B ../passes/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
cmp ../passes/build.json "$out/previous/build.json"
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
cp ../passes/full/results.json "$out/old/"
python -I -B exercise.py tests ../.. "$KIT" "$current" "$out/sample-tests.json" --lab "$out/old"
cmp sample-tests.json "$out/sample-tests.json"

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
    python -I -B ../passes/exercise.py positions ../.. "$KIT" "$2" "$out/$3-cases.json" --seed "$seed"
    compare_reports "$3-cases.json" "$out/$3-cases.json"
    python -I -B exercise.py games ../.. "$KIT" "$2" "$out/$3-games.json" --seed "$seed"
    compare_reports "$3-games.json" "$out/$3-games.json"
    python -I -B ../marked/exercise.py replay ../.. "$KIT" "$2" "$out/full/$1-replay.json" --lab "$out/full"
    compare_reports "full/$1-replay.json" "$out/full/$1-replay.json"
}

python -I -B ../marked/exercise.py positions ../.. "$KIT" "$current" "$out/retained.json" --seed 8196209374
compare_reports marked-retained.json "$out/retained.json"
python -I -B ../passes/exercise.py positions ../.. "$KIT" "$current" "$out/passes.json" --seed 8197027560
compare_reports pass-retained.json "$out/passes.json"
short_replay ranked "$RANKED"
short_replay reference "$previous"
short_replay trial "$current"
long_replay reference "$previous" previous
long_replay trial "$current" current
python -I -B test_games.py ../.. "$out/previous-games.json" "$out/current-games.json" --seed "$seed"
)
```
