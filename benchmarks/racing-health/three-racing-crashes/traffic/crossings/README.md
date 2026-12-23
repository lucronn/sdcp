# Two obstacles and a way to stay on the stripe

The orange squares cost health. The stripe pays points. One road put two squares directly across the stripe. On another, the second square left a car-width gap. The revised racer checks the next two obstacles against the positions where its steering can actually put the car. [Original camera measurements](camera.json) · [Steering change](planner.patch)

On Z3 the revised racer scored **675 with 0 crashes**. The selected racer scored **218 with 3 crashes**. Both scored **662 on T**. [Watch both roads](crossings.mp4)

It passed the six-road test.

| Road | Previous score / crashes | Revised score / crashes |
| --- | ---: | ---: |
| Z3 | 218 / 3 | 675 / 0 |
| S | 648 / 0 | 648 / 0 |
| T | 662 / 0 | 662 / 0 |
| E | 691 / 0 | 691 / 0 |
| A | 161 / 0 | 161 / 0 |
| 541409 (previously played) | 662 / 0 | 662 / 0 |

Scores are the best photographed life. The crash column counts every crash during the scheduled race. The short refill and stock courses run for 30 seconds. All other roads run for two minutes. [Six initial score pairs](primary.json)

The frozen notebook changed 7 out of 9,733 archived steering replies. All of T’s original replies matched. The rebuilt source package passed 726 tests. [Replay of the original 17 roads](archived.json) · [Build and source hashes](package.json)

[Original Linux captures](archives.json) · [Protocol registered before racing](registration.md) · [Download the frozen experimental notebook](https://github.com/lucronn/sdcp/releases/download/racing-scoring-crossings-records/trial.ipynb)

Reproduce the race checks with Python 3.12, the [practice dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, zstd and a C compiler. From this directory run `python verify_pairs.py /tmp/sdcp-scoring-crossings` with a new output path.
