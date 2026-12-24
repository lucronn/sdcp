# A faster check beneath the score digits

The score digits and refills are both blue. The selected contest driver applies its object filter below the digits to keep real refills that pass behind the score. On eight native races, 4,768 of 4,772 nonempty strips had no possible solid refill. The previous reader cleared every one of those strips. All 4,792 original steering replies replayed exactly. [Eligibility by road](score-strip-eligibility.json) · [Read-only reproduction](score_strip_census.py) · [Development issue](https://github.com/lucronn/sdcp/issues/180)

Test an early return in the selected notebook. Measure full decisions in four alternating pairs per road. Check the returned masks on original pictures, test border and grayscale cases, rebuild the original and trial notebooks, and retain the fallback reader for possible objects. [Frozen baseline](../before-the-descent/package.json)

[Watch the 27-second camera and CPU comparison](reading-the-score.mp4#t=0.1)

## Full-decision timing

The score digits and fuel refills are both blue. On eight recorded races, the driver could rule out a refill under the digits on 4,768 of 4,772 checks. Skipping the full search in those cases cut the CPU time for all 4,792 decisions by **3.1% on an Apple M4** and **3.6% on Ubuntu x86-64**. Every steering decision and every refill mask matched the original.

| Host | CPU for 4,792 decisions, old → new | Median decision, old → new | 95th percentile, old → new | Faster passes |
| --- | ---: | ---: | ---: | ---: |
| Apple M4 | 4.090 → 3.962 s | 0.815 → 0.786 ms | 0.981 → 0.968 ms | 4 of 4 |
| Ubuntu x86-64 | 12.972 → 12.505 s | 2.675 → 2.541 ms | 3.160 → 3.086 ms | 2 of 4 |

Each host ran four alternating pairs per road. Each pass measures one full decision at a time, after restoring the organizer observation. The table reports the median of the four passes. Ubuntu had two slower passes. [Mac timing](timing.json) · [Ubuntu timing](linux-timing.json) · [Raw samples](https://github.com/lucronn/sdcp/releases/tag/racing-score-strip-shortcut)

## Two new roads

On two new two-minute roads, both notebooks scored 658 and 662. All 1,198 steering replies and 4,792 camera frames matched.

| Fresh road | Original best life | New best life | Crashes, old / new | Steering replies changed | Camera frames changed |
| --- | ---: | ---: | ---: | ---: | ---: |
| 454926 | 658 | 658 | 0 / 0 | 0 of 599 | 0 of 2,396 |
| 798121 | 662 | 662 | 0 / 0 | 0 of 599 | 0 of 2,396 |

Scores come from the pictured HUD and crash cards. Each complete clock contains 599 decisions per car. [Originals and any repeats](archives.json) · [Pictured scores](fresh-roads.json)

The two notebooks matched across 596 decisions and decision pictures in the four standard Mac openings. On Ubuntu the three other stock games each matched on all 149 replies and 596 pictures. The flat and nested notebook save layouts produced the expected row. An archived four-game replay including Hextris matched 746 decisions. The portable build passed 759 tests. [Stock games and saves](stock.json) · [Archived games](other-games.json) · [Qualification](qualification.json)

The public practice installer downloaded and rebuilt the qualified notebook byte for byte. I selected this build for contest practice. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/racing-score-strip-shortcut/sdcp-contest.ipynb)

## Reproduce

Download this release’s assets into an empty directory. With Python 3.12, practice dependencies, libjpeg, tar with zstd, and a C compiler, stage the organizer kit and rebuild both notebooks. From this study directory run the following commands, replacing the shell variables with your paths.

```sh
gh release download racing-score-strip-shortcut --repo lucronn/sdcp --dir "$ASSETS"
python ../../submission-output/public-roster/hosted-linux/prepare.py "$STAGE" --release-file release.json
mkdir -p "$SCRATCH"
python verify_fresh.py "$ASSETS" "$STAGE/kit" "$SCRATCH"
python driver_profile.py check "$ASSETS/mac-decision-samples.json.gz"
mkdir -p "$SCRATCH/stock"
tar -xf "$ASSETS/mac-circuits.tar.zst" -C "$SCRATCH"
for game in blarglike cavebots asteroid_capitalist saves; do
  mkdir -p "$SCRATCH/stock/$game"
  tar -xf "$ASSETS/$game.tar.zst" -C "$SCRATCH/stock/$game"
done
python qualify.py "$SCRATCH" "$ASSETS"
```

[Recalculate both hosts’ timings and release criteria](qualify.py) · [Run the Ubuntu benchmark from the eight saved races](linux_replay.py) · [Patch](planner.patch) · [Border and grayscale tests](test_race_score_strip.py)
