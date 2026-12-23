# When the racer is running out of health

The racer gets points on the stripe, loses health off it and can collect blue squares to recover. The game also paints loose blue flecks after a refill. I taught the driver to ignore those flecks when it has at most two full rows of health left, its existing steering still leaves it off the stripe, and none of the apparent refills outside its body has a solid interior. [The picture that prompted the change](../road-marks.png) · [Exact implementation](low-health.patch)

In the first live experiment I had replaced the steering reply to one known picture. This general notebook found the same turn using the camera and steering queue alone. It reproduced all 599 controls from that crash-free S race, all 599 from the earlier 662-point T race and every recorded control on F, standard, W and X. [Archived controls and the two differences on the old S path](archived.json) · [Registered criteria](registration.md)

## Six complete head-to-head races

| Best score in one life / crashes | Release | Low-health reader |
| --- | ---: | ---: |
| S | 585 / 1 | 648 / 0 |
| T | 249 / 2 | 662 / 0 |
| F | 660 / 0 | 669 / 0 |
| Standard | 168 / 0 | 168 / 0 |
| W | 667 / 0 | 680 / 0 |
| X | 677 / 0 | 681 / 0 |
| **Six best lives / crashes** | **3,006 / 3** | **3,508 / 0** |

Every one of the 6,288 scheduled controls arrived. The candidate’s two-minute games on S and T also reproduced all 2,396 native camera pictures and all 599 controls from each earlier crash-free experiment. That includes every frame after the steering decision. [Watch the 32-second comparison](low-health.mp4) · [Scores, crashes and clocks](primary.json) · [Native camera and control comparisons](native-matches.json) · [Original race downloads](primary-archives.json)

The six-road result qualified the candidate for eleven more paired courses, three other stock games and both ordinary save layouts. Its portable source rebuilt the frozen notebook and passed all 721 installed package tests with six native helpers. [Source package identity](package.json) · [Regression runs](https://github.com/lucronn/sdcp/actions/runs/51287101254)

Rebuild the players and independently replay this first group with Python 3.12, the [practice dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, a C compiler, patch and zstd. Use a fresh output directory.

```sh
python verify_races.py /tmp/sdcp-low-health
```
