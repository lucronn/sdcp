# An earlier step toward a moving flower

In Blarglike, taking a step costs battery. Touching a flower gives the player more battery and a nutrient. The flower can move between the time the notebook sends an arrow and the time it sees the result. On the July board, the flower had five plausible next positions, including staying put. Every shortest route to those positions started by going down. [Watch the original pictures side by side](../../../media/practice-demos/shared-maze-arrow/shared-arrow.mp4)

The selected player waited for the picture. The trial sent Down at 6.8 seconds, once the organizer acknowledged its first arrow. At 7.2 seconds the camera showed the player two squares below its starting position. The selected player reached that square at 7.4. Both reached 20 points, at 28.0 and 28.4 seconds respectively. [Original decisions, receipts and pictures](results.json)

## Practice results

| Practice clock | Selected peak | Trial peak | Time to the lower peak, selected → trial |
|---|---:|---:|---:|
| July 23, 2026 · 30 seconds | 20 | 20 | 28.4 → 28.0 s |
| April 9, 2032 · 45 seconds | 104 | 104 | 44.2 → 43.0 s |
| October 17, 2033 · 45 seconds | 70 | 77 | 44.6 → 43.2 s |

On October's seventh floor, the trial collected an eleventh nutrient before the clock expired. The selected player finished with ten. The two fresh mazes met the registered score threshold. All six games delivered every scheduled decision, with zero errors or dropped replies. The organizer's local output had no raw score and wrote 0.0, so these measurements use the game pictures. They cover one known layout and two new ones. The trial remains experimental. [Acceptance checks](acceptance.json) · [Each score picture and input ledger](records/)

Seven early arrows ended on the expected square. The eighth collected a flower, which left the player on the intermediate square and increased its nutrients and charge. The first paired move on each daily maze produced the same position and counters **0.2 seconds earlier**. [Eight reconciled approaches](replay.json)

Both released notebooks also played a full ten-minute clock on October's board. [Long-game results and replay](ten-minutes/)

## What the player checks

The first arrow comes from the existing navigator. The new rule checks a complete visible room, one reachable target with enough separation from competing flowers, and every shortest path after a possible flower move. It declines when choices disagree. After issuing the common arrow, it waits for the pictured intermediate tile and the next movement or harvest. It checks the score and battery at both points. [Participant patch](planner.patch) · [Tests of movement, harvest, timing and ambiguity](test_shared_flower_arrow.py)

A separate replay runs the installed participant on the original JPEGs and checks its actions against the live ledger. For each proposed pair, a second implementation searches backwards from every possible destination to verify that the next arrow really was unique. [Player replay](replay.py) · [Per-move evidence](replay.json)

## Reproduce

The parent is the public `whole-line-fifteen` source package. The experiment used the public organizer kit, Python 3.12.11 and Pillow 13.0.0 on Apple silicon. Nine new tests brought the installed suite to 926 passing tests. [Parent download](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [Experimental notebook and camera archive](https://github.com/lucronn/sdcp/releases/tag/shared-maze-arrow) · [Installed test output](installed-tests.txt)

From the public checkout, set `kit` to the extracted public organizer dataset and `parent` to the parent release's `practice-source.tar.gz`. The rebuild needs the practice dependencies and a C compiler. The camera archive uses zstd.

```sh
study=benchmarks/maze-flower-approach/shared-arrow
python benchmarks/racing-health/racing-side-clearance/release_package.py \
  "$parent" "$kit" trial --study "$study" --tests test_shared_flower_arrow.py
python "$study/discovery.py" trial/installed
python "$study/measure.py" trial/installed
python "$study/cameras.py" restore decision-cameras.tar.zst restored
python "$study/replay.py" trial/installed "$kit" restored checked-replay.json
cmp checked-replay.json "$study/replay.json"
```

To play an independent pair, use the same installed notebook packages with `play.py`. For example, `python "$study/play.py" april trial trial "$kit" new-april-trial` runs the trial on the registered April clock. Each invocation starts a fresh notebook listener. [Dates and acceptance thresholds](registration.md) · [Issue 253](https://github.com/lucronn/sdcp/issues/253)
