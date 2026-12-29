# Another round

Both players won the first match. Revision 20 took the last twenty seconds off.

I fixed what happens after the win. SDCP went from **6/8 to 8/8 in Orchard Four** and from **39/48 to 41/48 across six familiar local practice games**. I froze the build and scoring rules before the new runs. [Watch the 70-second comparison](../../../media/practice-demos/second-match/another-round.mp4) · [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8195068714) · [Verified results](summary.json)

| Game | Ranked notebook #389 | Revision 20 | Revision 21 |
| --- | ---: | ---: | ---: |
| Orchard Four | 0 | 6 | 8 |
| Drift Buoys | 0 | 8 | 8 |
| Parcel Pop | 0 | 8 | 8 |
| Saffron Sprint | 0 | 8 | 8 |
| Tide Stones | 0 | 8 | 8 |
| Copper Range | 0 | 1 | 1 |
| Total out of 48 | 0 | 39 | 41 |

## What happened on screen

- **7.20 seconds** — SDCP clicked column six. The game acknowledged the click at 7.40 seconds and the disc landed at 7.80.
- **8.00 seconds** — The picture had settled. Four orange discs in the bottom row matched the drop the player had requested.
- **10.00 and 10.20 seconds** — The rules said the next match would start automatically. On two consecutive turns SDCP saw the same grid, all 42 spaces empty and the mouse released. The previous player kept looking for the discs from the first match.
- **10.20 seconds** — The old player waited. The new one chose the middle column in 16.76 ms. Point seven showed up 600 ms after that decision. Point eight arrived at 12.15 seconds.

The local score counts the first eight placements. I also checked the rest of the recording. SDCP repeated its six moves against the same opponent twice more. The screen showed a win at 8.00, 17.60 and 27.20 seconds, with 6, 12 and 18 discs placed. At 29.40 seconds SDCP clicked to open a fourth match. The recording ends with that disc in flight.

The two players saw identical pictures through the first different click. The [external check](boundary.py) reads the board and matches the stored click, its receipt and the visible score. The [recorded boards](boundary.json) use O for orange, P for purple and an asterisk for a highlighted winning disc. The [player](rematches.patch) locates its own grid and learns the two colors from play.

## What I tested

Each game ran for 30 seconds. The #389 column shows that notebook playing these six practice games. Kaggle grades a separate set of games. I reused the hashed recordings for #389 and revision 20 and ran revision 21 once per game. I replayed all 2,682 decisions from the reconstructed recordings and rechecked 10,728 pictures and 2,664 action receipts. The longest new decision took 110.496 ms against a 200 ms limit. [Browser results](rematch/results.json) · [Controls](rematch/controls.json) · [#389](rematch/ranked-replay.json) · [Revision 20](rematch/reference-replay.json) · [Revision 21](rematch/trial-replay.json)

I varied the screen size, board position, colors and restart wording in twelve rendered cases. Revision 20 started six games and stopped after the first match in all six. Revision 21 started and resumed all twelve. I repeated each ending with the board shifted. The new player waited in all twelve. These cases share one opponent strategy. The [regressions](test_rematches.py) also cover missing receipts, a moving disc, an early clear, conflicting controls, losses and draws. [Generator](variations.py) · [Previous cases](previous-cases.json) · [New cases](current-cases.json)

I built the notebook twice and matched the installed builder byte for byte. The serialized version used 708,776 bytes. The tests covered 34 modules in both a clean directory and a directory full of old files. I ran 1,112 installed tests, 230 regressions and 679 focused checks. I matched all 6,109 decisions in 41 earlier recordings, 447 puzzle moves and 596 starter turns. [Build](build.json) · [Restore](restore.json) · [Serialization](serialization.json) · [Installed tests](tests.json) · [Regressions](regressions.json) · [New tests](rematches-tests.json) · [Earlier games](history.json) · [Puzzles](retention.json) · [Starters](stock-comparison.json)

An early development check took 228.72 ms on its first turn. I kept that timing, repeated the check and ran the expanded suite on the final build. Both repeats passed. [Development timing](development-timing.json)

## Saving the recording

The previous six archives already held 4,133 of the picture files needed here. I reused those by SHA-256, kept the 126 new pictures and stored the complete action and timing records. The compressed set went from 20.17 MB to 1.05 MB including the index, a 94.8% reduction in additional storage. The smaller set relies on the [previous cameras](../pairing/rematch/cameras/). I restored and compared all 4,403 files byte for byte before replaying the three players. [Archive index](rematch/cameras/index.json) · [Storage code](cameras.py)

I measured the local work folder separately before publishing. Adding each file’s allocated size gave 208.29 MiB. APFS reported 39.89 MiB of blocks used exclusively by individual files. That figure excludes blocks shared between copies. The folder includes the build, raw evidence, tests and editing files. I checked the scores again after sharing duplicate files.

## Rebuild and replay

Run these commands from this folder. The first check needs Python 3.12 and Pillow. It validates the receipts and archive hashes, recomputes the totals and checks the 42 spaces on the recorded board.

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
pin=719409d21d88e27ad193f899d1af35300068ca7d8f13946a4a1e274b2b069cb9
previous="$out/previous/sdcp-contest.ipynb"
current="$out/current/sdcp-contest.ipynb"
python -I -B ../pairing/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
cmp ../pairing/build.json "$out/previous/build.json"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$previous" > "$out/restore.json"
cmp restore.json "$out/restore.json"

python -I -B variations.py "$out/previous/modules" "$KIT" "$out/before.json"
python -I -B variations.py "$out/current/modules" "$KIT" "$out/after.json"
cmp previous-cases.json "$out/before.json"
cmp current-cases.json "$out/after.json"

old="$out/columns"
python -I -B ../pairing/prepare.py ../.. ../pairing/build.json "$old"
mkdir "$out/column-camera"
cp ../pairing/rematch/cameras/columns.tar.xz "$out/column-camera/"
python -I -B "$old/archive.py" unpack "$out/column-camera" "$old"
cp ../pairing/rematch/results.json "$old/"
python -I -B test_rematches.py "$out/current/modules" "$KIT" .. "$old" "$out/drop-tests.json"
cmp rematches-tests.json "$out/drop-tests.json"

python -I -B prepare.py ../.. build.json "$lab"
python -I -B cameras.py restore "$lab" ../pairing/rematch rematch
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
)
```
