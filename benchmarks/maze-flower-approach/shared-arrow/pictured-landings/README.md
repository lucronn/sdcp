# Confirming a maze move through an overlay

The previous maze player treated any change to the room's walls as grounds to wait. Its own camera recorded a pickup message covering a remote tile in one room and a yellow marker fading off a wall in another. In both cases, the player's square, floor, battery, nutrients and score agreed with the second arrow it had already sent. [Original pictures](../ten-minutes/terrain-crops.png) · [Registered comparison](registration.md)

On the development board the revised notebook reached **floor 17 at 119.6 seconds**. The previous release finished on floor 16. Both had 21 nutrients, giving scores of **357 and 336**. At the two landings where the previous release waited, the revised player reached the same next picture **0.4 seconds after landing instead of 0.6**. The JPEGs matched byte for byte in both comparisons. On the second example two Left arrows had already been acknowledged when the new picture arrived. [Action receipts and timing](results.json) · [Watch the side-by-side replay](../../../../media/practice-demos/maze-pictured-landings/landing.mp4)

## Live practice results

| Two-minute board | Previous release | Revised player | Time to the lower peak, previous → revised |
|---|---:|---:|---:|
| Oct. 17, 2033 · development | 336 | 357 | 118.0 → 117.2 s |
| Oct. 18, 2033 · held out | 35 | 42 | 106.8 → 100.6 s |

On the held-out board, both players saw the same pickup at 14.6 seconds. The flower was still drawn to the left, but the nutrient count had already risen from three to four. The previous release walked left onto its square. The revised player turned right. Neither move collected another nutrient. Across three attempts their peaks were **28, 35, 4** and **28, 42, 10**, respectively. [Held-out camera and receipts](records/oct18-trial/) · [First differing decisions](results.json)

All four games completed the 120-second clock. The released participants reproduced all **2,396 actions** from the original decision pictures, with zero missing turns, errors, refusals, replacements or drops. These are pictured practice scores. The native raw score was empty and the local output rows held 0.0. The comparison covers two boards on one Mac. [Per-game audits](records/) · [Notebook and data release](https://github.com/lucronn/sdcp/releases/tag/maze-pictured-landings)

## What changed

The first two observations still check the entire room. At the final landing, the revised player can accept a distant open tile that now looks blocked. It checks every cell around the two steps and the target flower, preserves the exit and supplies, and rejects any newly opened passage. It then plans from the current picture. If the nutrient and battery already rose while the flower is still drawn, it uses the existing pickup memory so the same glyph cannot immediately count as another target. [Participant patch](planner.patch) · [Installed tests](installed-tests.txt)

On the same ten original camera sequences, the old release confirmed **8/10** landings and the revised release confirmed **10/10**. In each sequence, substituting the previous picture or the previous receipt made the revised player wait. These checks replay each already-issued pair independently. The fresh games allow the routes to diverge. [Original release on the recorded landings](probe-parent.json) · [Revised release](probe-trial.json) · [Replay code](probe.py)

The revised notebook also replayed all 597 decisions from the three original short games. Every action and the resulting eight approach records matched the previous release. [Replay counts and digest](earlier-games.json) · [Original three-game report](../replay.json)

The four live games used the same Mac, Python 3.12.11, Pillow 13.0.0 and organizer version as the ten-minute study. All 26 Blarglike assets matched the public asset manifest. [Runtime details](../ten-minutes/runtime.json)

## Reproduce

Download the parent package from the early-arrow release and the revised package and four camera streams from this experiment. Each participant directory needs its `sdcp-contest.ipynb`, `practice-source.tar.gz` and extracted source in `installed/`. Run the notebook's `native-helpers` cell from that directory to compile the six libraries. Use Python 3.12, the organizer's public kit and practice dependencies, and zstd on PATH. [Parent release](https://github.com/lucronn/sdcp/releases/tag/shared-maze-arrow) · [Revised notebook, practice records and cameras](https://github.com/lucronn/sdcp/releases/tag/maze-pictured-landings)

From the public repository, set `kit` to the organizer dataset and `parent` to the installed parent package. These commands rebuild the trial from the released parent and audit the four finished games from their original images.

```sh
study=benchmarks/maze-flower-approach/shared-arrow/pictured-landings
python benchmarks/racing-health/racing-side-clearance/release_package.py \
  "$parent/practice-source.tar.gz" "$kit" trial --study "$study" --tests test_pictured_landing.py
mkdir restored
tar -xf practice-records.tar.gz -C restored
for day in oct17 oct18; do
  for role in parent trial; do
    case_name="$day-$role"
    mv "$case_name-decisions.zst" "restored/$case_name/decisions.zst"
    package="$parent"
    if [ "$role" = trial ]; then package=trial; fi
    python "$study/experiment.py" audit "$day" "$role" "$package" "$kit" restored --records checked
  done
done
python "$study/compare.py" restored checked checked-results.json
cmp checked-results.json "$study/results.json"
```

The same entry accepts `play` to start a fresh organizer game. To repeat the ten isolated landings, use `probe.py ROLE PACKAGE/installed KIT OCTOBER_ARCHIVE/trial OUT.json` with the previous ten-minute trial's ledger and camera stream. [Original ten-minute data](https://github.com/lucronn/sdcp/releases/tag/maze-full-clock-october)
