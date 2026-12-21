# Steering from the center of the ship on two fresh courses

Measuring the ship's center cut its position error by two-thirds. I then let it steer. On two fresh Mac courses the trial earned **$3,260** against **$3,320** (-1.8%) and finished with **7 ships** against **9**. The trial missed the registered release conditions, so I kept the installed player.

| Seed | Installed game dollars | Trial game dollars | Installed ships | Trial ships | Identical opening pictures |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1784245782 | $1,730 | $1,680 | 4 | 5 | 7 |
| 642572600 | $1,590 | $1,580 | 5 | 2 | 7 |

I replayed 1,796 of 1,796 scheduled turns from their original pictures. The gateway recorded 0 errors, drops or refusals. On 2/2 courses the two players saw the same opening pictures through their first different input. Earnings are game dollars read from the HUD. The public organizer withheld its final score.

The test required at least 3% higher combined earnings, at least as many surviving ships, and complete runs with matched openings. The trial changed only the ship position used for navigation. On 898 earlier Mac and Linux pictures the other pointer decisions stayed identical. Both hosts built the same trial notebook and passed all 409 source tests. [Game replay](navigation.mp4) · [Frozen notebooks, seed salts and order](freeze.json) · [Four games](results.json) · [Fixed-picture check](fixed-pictures.json) · [Source changes](navigation.patch) · [Registered criteria](https://github.com/lucronn/sdcp/issues/68#issuecomment-7898720233)

[Download the decision pictures and controls](https://github.com/lucronn/sdcp/releases/download/flight-navigation-evidence/mac-navigation-pictures.tar.gz) and install Pillow 13.0.0 and NumPy 2.5.5 under Python 3.12. From the repository root, run:

```sh
python benchmarks/flight-shield-centers/evidence.py verify --navigation mac-navigation-pictures.tar.gz
python benchmarks/flight-shield-centers/confirmation/comparison.py mac-navigation-pictures.tar.gz navigation.mp4 --study benchmarks/flight-shield-centers/platform-turn/games --trial-name 'Ship center'
```
