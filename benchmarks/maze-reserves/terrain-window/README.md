# A wall made of letters

I picked up a snack. The game printed “+10 Battery” over the floor. For a moment, SDCP thought I’d built a wall.

I was rebuilding all 600 tiles to check five. Now I read just the strip under the letters. All 162,432 pixels matched across 57 checks.

The 34 decisions that needed a second look used **59% less CPU on Mac and 70% less on Ubuntu**. That was 34 of 4,796 moves. Across all four games I saved **2.0% on Mac and 1.9% on Ubuntu**.

At 115.2 seconds in the Dec 14 recording, the first scan marked tile 427 as a wall. SDCP compared the lettering with the previous view, kept the floor open and sent Left. At 115.6 seconds, the letters had cleared and the picture confirmed the move. The five tiles in the close-up cover 120 × 24 pixels. Both readers returned the same 2,880 RGB pixels.

[Watch the comparison](https://lucronn.github.io/sdcp/#replay-954491cca16e7d23) · [Download the film](../../../media/practice-demos/maze-terrain-window/five-tiles.mp4) · [Frame numbers and hashes](film.json) · [Original camera archive](../common-step/series-archives.json)

## What changed

I kept the small scan of the whole board. When a wall looks suspicious, the new reader builds up to five adjacent tiles at full detail with the same sampling and rounding as the old reader. If a second, different area needs checking in that picture, the original full-board reader takes over. The other 4,762 decisions never asked for the strip.

## CPU time in the player

I timed the complete decision, including the first scan and the move. Each row uses four pairs of runs on the same four recordings with alternating order. The times are medians in milliseconds, selected player first. The last two columns show per-decision percentiles over all 4,796 turns. [Protocol](protocol.md) · [Every paired result](results.json)

| Machine | 34 affected decisions | All 4,796 decisions | p95 | p99 |
| --- | ---: | ---: | ---: | ---: |
| Mac | 530.76 → 219.96 | 15,717.77 → 15,403.09 | 5.88 → 5.69 | 8.71 → 7.71 |
| Ubuntu | 1,332.22 → 395.17 | 31,378.61 → 30,778.02 | 10.71 → 11.09 | 20.65 → 20.07 |

Ubuntu’s 95th percentile rose by 0.38 ms. The two thresholds I set in advance were a 20% reduction on affected turns and at most a 2% increase overall. Both machines passed.

## What the players did

One move can require checking two pictures. In a separate pass I compared every requested strip against the same area from the full board. All 57 matched, as did the original readings, the 24 corrections, and every move and argument. The scores below come from the original recordings.

| Recording | Turns needing a check | Strips | Corrections | Peak on screen |
| --- | ---: | ---: | ---: | ---: |
| Dec 11 | 1 | 2 | 0 | 1,288 |
| Dec 12 | 6 | 10 | 4 | 416 |
| Dec 13 | 11 | 20 | 6 | 1,568 |
| Dec 14 | 16 | 25 | 14 | 900 |

The trial also reproduced **23,500 decisions** on earlier inputs covering racing, instructions, falling blocks, other games and older mazes. That brings the total to **28,296**. [Breakdown](regression.json) · [Saved checks](controls/)

## Live practice

I played one fresh 30-second game per player on each machine. Each pair matched all 149 pictures and commands. Each game returned 148 clean acknowledgments with zero input timeouts. All four runs reached **30 points on floor 6** at 29.4 seconds. The practice runner reported zero in its separate score field.

| Machine | Median elapsed time per reply | p95 elapsed | Commands executed on the same frame |
| --- | ---: | ---: | ---: |
| Mac | 7.412 → 7.405 ms | 13.85 → 12.08 ms | 147 of 148 |
| Ubuntu | 17.140 → 16.385 ms | 29.55 → 27.27 ms | 113 of 148 |

## Development build

The selected package passed 1,076 tests and the trial passed 1,081 on each machine. I installed the change in the separate development build. It passed all 1,070 of its tests, then replayed the four mazes with all 4,796 replies and 133 early moves matching the original recordings. I kept [maze-common-step](../common-step/qualification.md) as the contest selection.

[Installation and replay](development.json) · [Trial notebook, source and measurements](https://github.com/lucronn/sdcp/releases/tag/maze-terrain-window) · [Issue 338](https://github.com/lucronn/sdcp/issues/338)

## Check the results

The public archives contain the step clocks, observed states, strip requests and the two live ledgers per host. I removed machine-specific path prefixes from test logs. Start in this directory with Python 3.12. Pick an empty directory for WORK. The checker reads all 40 replays per host, including the eight passes with pixel tracing. [Archive sizes and hashes](archives.json) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52149328101) · [Registered protocol](https://github.com/lucronn/sdcp/blob/352d3a72ab5b8984bc9b5e5bafad86ee4638318e/benchmarks/maze-reserves/terrain-window/protocol.md)

```sh
gh release download maze-terrain-window --repo lucronn/sdcp --pattern 'window-*.zip' --dir "$WORK"
python - "$WORK" <<'PY'
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

root = Path(sys.argv[1])
for host, record in json.loads(Path("archives.json").read_text()).items():
    path = root / record["name"]
    assert path.stat().st_size == record["bytes"]
    assert sha256(path.read_bytes()).hexdigest() == record["sha256"]
    with ZipFile(path) as files:
        files.extractall(root / host)
PY
python -B verify_clocks.py "$WORK/mac" "$WORK/ubuntu" --check
python -B regression.py --verify controls > "$WORK/other-games.json"
diff -u regression.json "$WORK/other-games.json"
```

To collect new times, follow the [Ubuntu workflow](../../../.github/workflows/compare-maze-terrain-window.yml). It uses the organizer environment, libjpeg, zstd, a practice browser and the GitHub CLI. The [builder](build_trial.py) starts with the pinned [maze-common-step](../common-step/selection.json) source and applies the [reader change](window.patch) and [regression tests](test_terrain_window.py). The [film script](film_window.py) uses the same archive and installed player.

```sh
python -Bu pair_clocks.py "$WORK/new"
python -Bu live.py "$WORK/new/live" --play "$WORK/new/packages/trial/kit" "$WORK/new/packages/trial/source" "$WORK/new/packages/trial/sdcp-contest.ipynb" "$WORK/new/candidate"
mkdir -p "$WORK/cameras"
python -B film_window.py "$WORK/cameras" "$WORK/new/candidate/installed" "$WORK/five-tiles.mp4"
```

The extra Mac check uses the [original replay inputs](../common-step/qualification.md#reproduce-the-checks). In the commands below, BOOK is the trial notebook, PLAYER is the installed player from the live trial and OUTPUT is a fresh directory. Use the same frozen readers as in that qualification.

```sh
python -B ../../racing-health/visible-bottom/replay_release.py "$BOOK" "$RACING_READER" "$KIT" --trace-maze > "$OUTPUT/racing.json"
python -B ../nearby-exit/instructions.py "$BOOK" "$READER" "$KIT" "$INSTRUCTIONS" --package package.json > "$OUTPUT/instructions.json"
python -B regression.py --mixed "$BOOK" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER" > "$OUTPUT/mixed.json"
python -B regression.py --blocks "$BOOK" "$PLAYER" "$READER" "$KIT" > "$OUTPUT/blocks.json"
python -B regression.py --verify "$OUTPUT" > "$OUTPUT/verified.json"
diff -u regression.json "$OUTPUT/verified.json"
```
