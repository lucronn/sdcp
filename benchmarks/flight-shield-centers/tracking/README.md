# Fifteen pixels

I got the median aiming error down from **15.72 to 6.67 pixels** on two recorded flights. Then I played two fresh ones. The revised pilot collected **$40 less** and lost **six more ships**. I kept the original player. [Watch the 41-second comparison](../../../media/practice-demos/flight-cockpit-motion/fractional-motion.mp4) · [Scores and commands](results.json)

| Fresh course | Original cash | Trial cash | Original ships lost | Trial ships lost |
| --- | ---: | ---: | ---: | ---: |
| I | $1,510 | $1,510 | 6 | 8 |
| J | $1,630 | $1,590 | 3 | 7 |
| Total | **$3,140** | **$3,100** | **9** | **15** |

I required at least $3,297 and at most nine losses. On each course, both pilots received identical pictures through their first different command. On frame 52, at 2.60 seconds, both were holding S and firing. The first pointer position moved from (1471, 297) to (1481, 299). The pictures first differed on frame 57. The new pilot lost its first ship at 13.8 seconds on both courses. The original held on until 33.0 and 32.2 seconds. The trial ran through all eight ships on I. Its result card confirmed $1,510 before the restart.

Each pilot played each course once, in opposite order on the two Ubuntu workers. All four 85-second runs drew 1,700 frames. Each delivered 1,696 camera pictures, 424 replies and 423 following action receipts. I reconstructed all 1,696 serialized requests across the four games, replayed the pilots and matched every command. There were zero input timeouts and zero drops. I read the cash and ship losses from the game. The organizer returned a missing raw score and a 0.0 Parquet row each time. These are practice measurements. [First games](https://github.com/lucronn/sdcp/actions/runs/52118919550) · [What I required](protocol.md)

## What changed in the pictures

The old pilot shrank each picture to 200 pixels wide. One step down on that grid means eight pixels on the original screen. On [course G at 68 seconds](g-tracks.jsonl) a ship flew left. Rounding made it look like it had also moved eight pixels down in a tenth of a second.

I used the brightness of 15 pixels to locate the white cockpit between its red wings. The new reading put its vertical movement at **0.02 pixels up**. Looking 0.58 seconds ahead, the first pointer position missed that cockpit by **0.9 pixels**. The old one missed by **66 pixels**. On [course H at 12.4 seconds](h-tracks.jsonl) the ship started leveling out and the new aim missed by **48.1 pixels**. The old one missed by **3.4**. I chose both examples after measuring the two flights.

| Original camera | Paths measured | Median distance in pixels | 90th percentile in pixels | Within 15 pixels |
| --- | ---: | ---: | ---: | ---: |
| [D, used for tuning](d.json) | 201 of 378 | 10.18 → 6.84 | 53.65 → 51.74 | 108 → 130 |
| [G](g.json) | 202 of 380 | 16.78 → 6.91 | 54.01 → 51.44 | 95 → 141 |
| [H](h.json) | 189 of 365 | 14.02 → 6.48 | 53.60 → 51.44 | 95 → 127 |

Each row compares the two pilots on the same recorded paths. On G and H I could follow 391 of 745 targets long enough to measure the first forecast. I lost 303 along the way, 49 were unclear at the start and two went beyond the recording. The new aim was closer on 230 paths, farther away on 108 and tied on 53. On the 0.58-second forecasts it changed, 64 of the 68 misses over 25 pixels were larger vertically than horizontally.

I checked the cockpit in the original full-size pictures just before and after the predicted time and interpolated between them. A nearby ship can cross the old aim point. These distances measure how well I followed one ship. I used fresh games to test earnings. [Plan and exclusions](protocol.md) · [Measurement code](tracking.py) · [Original recordings](../approach/archives.json)

## Reproduce the comparison

The [selected notebook](../../maze-reserves/harvest-step/selection.json) and [trial](candidate.json) both use seven native libraries. The trial adds one [change to the player](motion.patch) and [eight tests](test_cockpit_motion.py). [Build receipt](package.json) · [Original practice workflow](../../../.github/workflows/flight-cockpit-motion.yml)

Use Python 3.12 with the [public practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg headers, C and C++ compilers. From this folder, set `WORK` to an empty directory and stage the selected player. The build runs all 1,047 installed trial tests.

```sh
python -B - "$WORK" <<'PY'
from pathlib import Path
from runpy import run_path
import sys
from tracking import BENCH, SELECTED, read

root = Path(sys.argv[1]).resolve() / "selected"
prepare = run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))
prepare["stage"](root, notebook_release=read(SELECTED / "selection.json"), keep_source_archive=True)
run_path(str(BENCH / "four-in-a-row/build.py"))["install_helpers"](root)
PY
python -B build.py "$WORK/selected/practice-source.tar.gz" "$WORK/selected/kit" "$WORK/trial"
for run in d g h
do
    python -B tracking.py "$run" "$WORK/earlier" "$WORK/selected/kit" "$WORK/selected/source" "$WORK/trial/installed" --samples "$WORK/$run-tracks.jsonl" > "$WORK/$run.json"
    cmp "$WORK/$run.json" "$run.json"
    cmp "$WORK/$run-tracks.jsonl" "$run-tracks.jsonl"
done
python -B games.py "$WORK/selected/kit" "$WORK/selected/source" "$WORK/trial/installed" --check
python -B show_motion.py "$WORK/earlier" "$WORK/selected/kit" "$WORK/trial/installed" "$WORK/fractional-motion.mp4"
```

The last command uses FFmpeg. The [film receipt](film.json) lists each source picture by frame and digest. The [verification](verify_pairs.py) rebuilds the serialized organizer requests, replays both pilots, reads the cash and reserve displays again and checks the original Parquet rows. [Archive digests](archives.json) · [Released trial and paired cameras](https://github.com/lucronn/sdcp/releases/tag/flight-cockpit-motion) · [Issue 329](https://github.com/lucronn/sdcp/issues/329)
