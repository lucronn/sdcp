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

## Eleven more roads

The first eight had been played with earlier entrants. The last three were drawn and published before either entrant saw them. Scores show the best life in each two-minute race.

| Road | Previous score / crashes | Candidate score / crashes |
| --- | ---: | ---: |
| E | 691 / 0 | 691 / 0 |
| O | 644 / 0 | 642 / 0 |
| P | 665 / 0 | 665 / 0 |
| Q | 664 / 0 | 672 / 0 |
| R | 671 / 0 | 682 / 0 |
| U | 694 / 0 | 694 / 0 |
| V | 676 / 0 | 678 / 0 |
| Y | 221 / 3 | 679 / 0 |
| Z1 (912898) | 674 / 0 | 677 / 0 |
| Z2 (614149) | 685 / 0 | 685 / 0 |
| Z3 (473280) | 205 / 3 | 218 / 3 |
| **Eight earlier roads** | **4,926 / 3** | **5,403 / 0** |
| **Three new roads** | **1,564 / 3** | **1,580 / 3** |

On road U the previous notebook missed the decisions at frames 8 and 12 on its first attempt. The first pair scored 691 / 0 and 694 / 0 (score / crashes). The one allowed repeat scored 694 / 0 and 694 / 0, with 599 and 599 of 599 controls. Only this pair was replaced in the qualification totals. [Original eleven pairs](regression.json) · [Repeat rule and first-attempt clocks](repeat-u.md) · [Repeat recording](repeat-archives.json) · [Final eleven-road scores](qualified-regression.json) · [Photographed crash scores](regression-cards.png)

Across **17 practice roads**, the new notebook scored **10,491** against **9,496**, adding up each road’s best life. It crashed **3 times**, down from **9**, and finished **16 of 17** roads without a crash. I selected this notebook for the contest. [Selection checks](qualification.json) · [Selected release](https://github.com/lucronn/sdcp/releases/tag/low-health-racer)

The remaining three crashes all came on seed 473280. The new driver reached its first crash at 38.25 seconds with 218 points, and the previous notebook reached it at 36.90 seconds with 205 points. [All three scorecards per notebook](regression-cards.png)

Blarglike, Cavebots and Asteroid Capitalist matched the previous notebook on all 447 controls and 1,788 camera pictures. The notebook executed all 24 cells in both Kaggle input layouts and wrote the expected practice placeholder. Its source package rebuilt the notebook byte for byte and passed 721 installed tests with six native helpers. [Game and save results](stock-results.json) · [Package identity](package.json) · [Stock and save archives](stock-archives.json)

Rebuild both players, independently replay the 17 road pairs and the U repeat, then verify the stock games, saves and installed package with Python 3.12, the [practice dependencies](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), libjpeg, a C compiler, patch and zstd. Use a fresh output directory.

```sh
python verify_races.py /tmp/sdcp-low-health --regression
```
