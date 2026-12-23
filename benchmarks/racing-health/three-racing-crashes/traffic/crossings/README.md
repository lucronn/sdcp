# Two obstacles and a way to stay on the stripe

The orange squares cost health. The stripe pays points. One road put two squares directly across the stripe. On another, the second square left a car-width gap. The revised racer checks the next two obstacles against the positions where its steering can actually put the car. [Original camera measurements](camera.json) · [Steering change](planner.patch)

On Z3 the revised racer scored **675 with 0 crashes**. The selected racer scored **218 with 3 crashes**. Both scored **662 on T**. [Watch both roads](crossings.mp4)

It passed the six-road test. The revised racer finished **21 of 22 roads crash-free**, against **20 of 22**. Adding the best score from each road gave **13,601** against **13,145**. On three previously unplayed roads it scored **1,831** against **1,831** with 1 crash against 1 crash. The previous notebook stays selected. On V the revised racer scored 677 against 678, one point below the registered total for the remaining familiar roads.

| Road | Previous score / crashes | Revised score / crashes |
| --- | ---: | ---: |
| Z3 | 218 / 3 | 675 / 0 |
| S | 648 / 0 | 648 / 0 |
| T | 662 / 0 | 662 / 0 |
| E | 691 / 0 | 691 / 0 |
| A | 161 / 0 | 161 / 0 |
| 541409 (previously played) | 662 / 0 | 662 / 0 |
| F | 669 / 0 | 669 / 0 |
| STOCK | 168 / 0 | 168 / 0 |
| W | 680 / 0 | 680 / 0 |
| X | 681 / 0 | 681 / 0 |
| O | 642 / 0 | 642 / 0 |
| P | 665 / 0 | 665 / 0 |
| Q | 672 / 0 | 672 / 0 |
| R | 682 / 0 | 682 / 0 |
| U | 694 / 0 | 694 / 0 |
| V | 678 / 0 | 677 / 0 |
| Y | 679 / 0 | 679 / 0 |
| Z1 | 677 / 0 | 677 / 0 |
| Z2 | 685 / 0 | 685 / 0 |
| 841232 (new) | 698 / 0 | 698 / 0 |
| 600198 (new) | 441 / 1 | 441 / 1 |
| 252506 (new) | 692 / 0 | 692 / 0 |

Scores are the best photographed life. The crash column counts every crash during the scheduled race. The short refill and stock courses run for 30 seconds. All other roads run for two minutes. [Six initial score pairs](primary.json) · [Remaining scores](regression.json) · [Final qualification](qualification.json)

On Z3 the revised racer independently reproduced the one-reply rescue. On T it followed the previous release exactly. In each comparison all 599 steering decisions and all 2,396 camera frames matched. [Frame-by-frame comparison](trajectories.json)

The frozen notebook changed 7 out of 9,733 archived steering replies. All of T’s original replies matched. The rebuilt source package passed 726 tests. [Replay of the original 17 roads](archived.json) · [Build and source hashes](package.json)

[Original Linux captures](archives.json) · [Protocol registered before racing](registration.md) · [Download the frozen experimental notebook](https://github.com/lucronn/sdcp/releases/download/racing-scoring-crossings-records/trial.ipynb)

On V the first steering difference came at 105.80 seconds, after 2,120 matching camera frames. The previous racer waited and moved up. The revised racer steered left. [Watch the 10-second comparison](road-v.mp4) · [Steering and complete race scores](v-camera.json)

[Other stock games and both notebook save layouts](stock-results.json)

Reproduce the race checks with Python 3.12, the [practice dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, zstd and a C compiler. From this directory run `python verify_pairs.py /tmp/sdcp-scoring-crossings` with a new output path.
