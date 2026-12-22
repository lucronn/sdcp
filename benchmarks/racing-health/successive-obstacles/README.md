# Two obstacles, one health bar

The released racer crashed five times in two minutes on the same road. The trial finished without a crash. Its best score went from **117 to 674**. The car’s full-health rule normally makes a hit cheap throughout its plan. The trial checks the visible column the car will occupy after its already-queued keys. When two orange obstacles in that column are separated by at least a car length of clear road, the planner charges its ordinary collision cost. It checks the next picture again. [Watch the first different move](two-obstacles.mp4#t=2) · [Watch the first crash on E](two-obstacles.mp4#t=8)

| Course | Time | Best score, release → trial | Game overs, release → trial | Last picture, release → trial |
| --- | ---: | ---: | ---: | ---: |
| E · repeated crash | 120 s | 117 → 674 | 5 → 0 | 86 → 674 |
| F · fresh | 120 s | 575 → 578 | 1 → 1 | 575 → 578 |
| G · fresh | 45 s | 126 → 125 | 1 → 1 | 84 → 86 |
| A · refill course | 30 s | 165 → 78 | 0 → 1 | 165 → 78 |
| Stock | 30 s | 169 → 163 | 0 → 0 | 169 → 163 |

On the refill course the trial crashed once and its best score fell from 165 to 78. I kept the released driver. [Registered test](https://github.com/lucronn/sdcp/issues/130) · [Every score, game over and changed move](results.json) · [Selection](selection.json)

## What the cameras showed

At 12.40 seconds on E the two live drivers had seen the same decision picture and chose different controls. Feeding the release’s original requests to the trial changed 25 of its 599 responses. The comparison includes the camera history and already-queued keys. [See the two pictured obstacles](first-turn.jpg) · [Frozen contestant change](successive.patch) · [Compare all five scores](two-obstacles.mp4#t=19)

On the refill course the first different move came at 2.00 seconds. The trial queued four frames left. The release waited three frames and then went up for one. [The obstacles in that picture](refill-encounter.json)

The trial’s first result card read **60** at 15.2 seconds. It restarted and reached 78. The release finished the same course with 165 points. [Watch the two cars](two-obstacles.mp4#t=15)

The original practice reader left the score blank on some Linux result cards. For this comparison I transcribed the printed **Score** line from each distinct card crop, checked each against its full camera frame and counted each transition from racing to the menu once. The best is the largest corroborated HUD or printed result score. The last number is the score at the final participant decision. The fresh roads and the qualification rule were registered before play. The rule counted crashes separately from points. [Read the original score lines](card-sheet.png) · [Transcriptions by original crop](card-labels.json)

## Reproduce the comparison

Each pair ran on a separate native x86-64 Linux worker, using the July 23 organizer gateway and identical seed and course within a pair. Both notebooks rebuilt from the public practice source. The release passed 554 tests and the trial passed 558. Across the ten games the original participants made 3,440 decisions. The independent checker replays each original request and rechecks pictures, accepted controls, score ledgers and the Parquet rows. The organizer supplied no raw racing score and wrote 0.0 to its saved rows. [Capture job](https://github.com/lucronn/sdcp/actions/runs/51046131771) · [Files, sizes and checksums](archive.json)

[E cameras](https://github.com/lucronn/sdcp/releases/download/successive-racing-obstacles/e.tar.zst) · [F cameras](https://github.com/lucronn/sdcp/releases/download/successive-racing-obstacles/f.tar.zst) · [G cameras](https://github.com/lucronn/sdcp/releases/download/successive-racing-obstacles/g.tar.zst) · [A cameras](https://github.com/lucronn/sdcp/releases/download/successive-racing-obstacles/a.tar.zst) · [Stock cameras](https://github.com/lucronn/sdcp/releases/download/successive-racing-obstacles/stock.tar.zst)

With Python 3.12, libjpeg, a C compiler, patch and zstd, run the verifier from the public repository. [Release downloads](https://github.com/lucronn/sdcp/releases/tag/successive-racing-obstacles)

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/racing-health/successive-obstacles/verify.py /tmp/verify-successive-obstacles
```
