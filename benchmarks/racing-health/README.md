# What a full-health car can afford

At 2.6 seconds, both cars saw the same cluster of orange squares. The original driver went right. The trial moved up the green stripe. At 3.2 seconds the original had 14 points and the trial had 16. The square at the bottom of each picture is the car. The stripe changes from green to purple when the car leaves it. [Watch the ten-second comparison](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/racing-health.mp4) · [Original decision pictures](races/short)

| Two minutes on the organizer’s Off Line track | Original | Full-health trial |
| --- | ---: | ---: |
| Highest score on screen | 681 | 700 |
| Racing pictures on the green stripe | 564 / 597 | 584 / 597 |
| Decisions delivered | 599 | 599 |
| Race endings | 0 | 0 |
| Dropped or refused actions | 0 | 0 |

The original driver used the same cost for every predicted contact with an orange square. The trial lowers that cost after the car appears at least 98% filled in two consecutive pictures. A damaged or unreadable car restores the original cost. Each notebook chose its own route from the organizer’s pictures and control history. The organizer’s public kit returned no score reading. These numbers came from the race HUD. [Policy change](health.patch) · [Two-minute game receipts and calculations](short-results.json) · [Selection rules recorded before play](https://github.com/lucronn/sdcp/issues/17)

On 12 independently generated JPEG courses the trial won all 12. The original scored 11,577 points and the trial scored 12,125. Both finished every course. The trial spent 441 frames touching obstacles, up from 104. These are simulated courses with their own scoring scale. [Every decision and its outcome](course-runs)

The two-minute result qualified the trial for a full ten-minute game. Release selection is pending that comparison. [Experiment status](https://github.com/lucronn/sdcp/issues/17)

### Reproduce the measurements

From the repository root, run the following with Python, Pillow and Polars installed. It replays all 24 generated runs, checks each original organizer receipt, reads the pictured scores and checks where the two notebooks first gave different controls for the same image.

```sh
python benchmarks/racing-health/check.py --short-only > /tmp/racing-health-short.json
diff -u benchmarks/racing-health/short-results.json /tmp/racing-health-short.json
```

The film contains the original five decision pictures per second. To rebuild it with FFmpeg, run `python benchmarks/racing-health/film.py benchmarks/racing-health/races/short benchmarks /tmp/racing-health.mp4 /tmp/health-film.json` and compare the source hashes to `benchmarks/racing-health/film.json`.
