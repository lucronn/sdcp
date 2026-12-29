# One disc left

I gave SDCP 8/8 in Tide Stones. It had one black disc left. My test counted the first eight legal moves and then politely stopped paying attention.

**Revision 22 missed the target.** It played six more moves, then waited for an opponent who had to pass. The two players saw identical pictures until their answers differed at 11.60 seconds. I kept the 45-second match and the missed camera turns so the next comparison starts from the actual result.

[Slow comparison](../../../media/practice-demos/marked-reply/one-disc-left.mp4) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8196209374) · [First result](https://github.com/lucronn/sdcp/issues/399#issuecomment-8196428761) · [Measurements](summary.json)

## What the camera showed

| In the 45-second game | Revision 21 | Revision 22 |
|---|---:|---:|
| Black placements confirmed in later pictures | 11 | 17 |
| Last visible change | 11.60 s | 16.95 s |
| Black discs | 1 | 12 |
| White discs | 25 | 25 |
| Legal moves left for Black | 8 | 14 |
| Game finished | No | No |
| Longest measured reply | 55.5 ms | 63.4 ms |

White's last disc carried a small orange dot. An empty square with the same dot was a move suggestion. Five of the eight pixels SDCP sampled near the center looked white. It needed six.

I added a second look around the dot. All sixteen samples there looked white. SDCP checked that a legal move by White could produce the piece it saw and turn precisely three black discs white. It then clicked on the right edge at (566, 236). The camera showed two white discs turning black 350 ms later. The search budget stayed at 450,000 nodes.

[Actual samples](samples.json) · [Player change](marked.patch) · [All recorded moves](full/results.json) · [Independent board reader](whole.py)

## Two ways to miss

1. I required at least twelve extra moves and a finished game. After six extra moves the same problem appeared on Black's own piece. White had zero legal moves. SDCP waited for White for the remaining 28 seconds.
2. I also required complete camera records. The first aiming run missed frame 356 after a 227.748 ms reply. The disc game missed frame 136 after a 155.568 ms reply. I kept those [timings and evidence hashes](first-clock-check.json) and [recorded the failure](https://github.com/lucronn/sdcp/issues/399#issuecomment-8196428761) before repeating both with other checks paused. Both repeats received all 149 requests.

In the complete recordings both revisions scored **41/48** across the same six 30-second practice games. The first answer changed only in Tide Stones. These are local tests. Kaggle grades a separate set of games.

I used the [registration comment number](https://github.com/lucronn/sdcp/issues/399#issuecomment-8196209374) as the seed for 24 new positions, 12 playing each side. They use the same rules and different boards, colors, scales and JPEG settings. The old reader chose a legal move in zero. The new one did so in all 24. Both withheld every click on 96 damaged or inconsistent pictures.

[Earlier replies](previous-cases.json) · [New replies](current-cases.json) · [Six-game comparison](rematch/results.json) · [Longer comparison](full/results.json)

## Checks and storage

The two builds matched byte for byte. All 34 modules installed cleanly and replaced stale copies. The serialized notebook took 709,532 bytes. I ran 1,112 package tests, 230 regressions and 687 focused checks. All 447 puzzle decisions and 596 starter-game decisions matched.

Two checks exceeded 200 ms while several jobs shared the Mac. One setup decision took 207.47 ms and one of the 6,109 historical decisions took 297.18 ms. The setup passed twice in isolation. All 6,109 decisions then matched in isolation and the longest took 186.83 ms. [Timing comparison](development-timing.json) · [First historical run](replay-under-load.json) · [Isolated run](history.json)

The [camera archive](cameras/index.json) stores 11 new JPEGs and reuses 4,444 by hash from earlier recordings or the same archive. It takes 589,067 bytes including the index. The complete compressed copies took 20,624,932 bytes. I restored the complete comparisons from those files, regraded them and reproduced all 3,130 decisions. The six short games include notebook #389, revision 21 and revision 22. The longer pair includes revisions 21 and 22.

## Rebuild and replay

Run this from the `marked` directory with Python 3.12, Pillow and Git. It checks the hashes and action receipts, restores the disc pictures from both recording windows and reads every visible board again.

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
pin=d07307bfb46ddecbee40b07c82ce50aabf35e39f881b66ed20d8f7f17b6429c7
long=43101f9fdba4d9b73f5d8dad6afb2cbd05bc5e821c944803e29667966a528241
seed=8196209374
previous="$out/previous/sdcp-contest.ipynb"
current="$out/current/sdcp-contest.ipynb"
python -I -B ../rematches/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/previous"
cmp ../rematches/build.json "$out/previous/build.json"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$out/current"
cmp build.json "$out/current/build.json"
python -I -B restore.py ../.. "$SOURCE" "$out/current" "$previous" > "$out/restore.json"
cmp restore.json "$out/restore.json"

python -I -B prepare.py ../.. build.json "$lab"
python -I -B cameras.py restore ../.. . "$out"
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
ln -s "$lab/pairs/discs-reference" "$out/old/pairs/discs-trial"
cp ../rematches/rematch/results.json "$out/old/"
python -I -B exercise.py tests ../.. "$KIT" "$current" "$out/marked-tests.json" --lab "$out/old"
cmp marked-tests.json "$out/marked-tests.json"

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
    python -I -B exercise.py replay ../.. "$KIT" "$2" "$out/full/$1-replay.json" --lab "$out/full"
    compare_reports "full/$1-replay.json" "$out/full/$1-replay.json"
}

short_replay ranked "$RANKED"
short_replay reference "$previous"
short_replay trial "$current"
long_replay reference "$previous" previous
long_replay trial "$current" current
)
```
