# A second generator 28 seconds sooner

At 2.2 seconds on the August map, both players had read “Contains Generator bot.” At 2.8 seconds the trial clicked the block. The released player went to inspect another robot and came back. The trial bought its second generator at **29.0 seconds**, and the released player bought its second at **57.2**. Both purchases cost six stone. [Watch the comparison](mine-or-scout.mp4) · [Original tooltip](generator-tooltip.jpg) · [Released payment](released-second-generator.jpg) · [Trial payment](trial-second-generator.jpg)

| Map and driver | First confirmed dig | First paid building | Blocks dug | Buildings bought |
| --- | ---: | ---: | ---: | ---: |
| August · released | 5.4 s | 18.0 s | 17 | 2 |
| August · trial | 4.8 s | 14.6 s | 18 | 2 |
| November · released | 6.6 s | 18.8 s | 19 | 4 |
| November · trial | 6.6 s | 18.8 s | 19 | 4 |

At the first different decision, the next uninspected robot was farther away than the known generator. Even its best possible role could not change which block the planner would dig. The trial keeps scouting whenever an unknown robot could tie or beat the best current choice. [Policy change](scouting.patch) · [Four decision cases](test_choice.py)

Each 90-second game drew 1,800 frames and answered all 449 scheduled turns. Across the November pair, all 449 controls and all 1,796 camera pictures matched. Eleven block positions showed different rock types across the two opening maps. Every player showed 89 seconds of continuous battle. The organizer supplied no raw score and saved zero for each game. The short test met the threshold for a ten-minute comparison. [Frame-by-frame scorecards](results.json) · [Thresholds registered before play](https://github.com/lucronn/sdcp/issues/115)

## Reproduce the measurements

Each archive keeps the original camera pictures, controls, organizer receipt and Parquet row. The verifier checks their hashes, replays the independent readers and compares the debit after each purchase. The published practice source and patch rebuilt both notebooks byte for byte, and the trial source passed 535 tests. [Original games](https://github.com/lucronn/sdcp/releases/tag/mine-scouting-evidence) · [Archive hashes](archives.json) · [Notebook hashes](identity.json) · [Source tests](source-tests.txt)

From the publishing checkout, with Python 3.12, Pillow, NumPy, Polars and Zstandard installed, run:

```sh
python benchmarks/cavebots/scouting-order/check_release.py /tmp/sdcp-cave-scouting
```

## The ten-minute games

On the August map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 71 and bought three. On the November map both dug 104 and bought 15. Each player was still on the battle screen in its last picture. On the August map, the released player answered 2,997 of 2,999 scheduled turns. I kept the released notebook. The test required a complete record from each game. [Watch the comparison](https://lucronn.github.io/sdcp/#replay-e52c162a49211360) · [See the first camera gap](https://lucronn.github.io/sdcp/#replay-e52c162a49211360?t=12.8) · [Selection record](selection.json)

| Map and player | Blocks dug | Paid buildings | Longest continuous battle shown | Scheduled replies | Delivered camera frames |
| --- | ---: | ---: | ---: | ---: | ---: |
| August released | 71 | 3 | 476.8 s | 2,997 / 2,999 | 11,988 / 11,996 |
| August trial | 94 | 10 | 599.0 s | 2,999 / 2,999 | 11,996 / 11,996 |
| November released | 104 | 15 | 599.0 s | 2,999 / 2,999 | 11,996 / 11,996 |
| November trial | 104 | 15 | 599.0 s | 2,999 / 2,999 | 11,996 / 11,996 |

I ran the two maps concurrently on the same Mac. The release played first on the August map and the trial played first on the November map. Each row is the original attempt. For each player and map, the first 449 controls and 1,796 delivered images matched its separate 90-second game. The organizer drew 12,000 frames per game and saved zero in every Parquet row. It supplied no raw game score. [Measured outcomes and the exact missing frame numbers](full-results.json) · [Original camera records and inputs](https://github.com/lucronn/sdcp/releases/tag/mine-scouting-full-games)

The missing August pictures cover 113.85–114.00 and 122.65–122.80 game seconds. The missing observations interrupt the verified battle clock. No defeat screen appeared in the August baseline. All 2,999 controls and 11,996 delivered images matched between the November players. Their two MP4 files have identical bytes and share one gallery entry. The full-length movies keep the original 20 Hz timing and show a labeled card for each missing camera frame. The archives retain every picture the organizer delivered. [Video checksums, frame counts and decoded spot checks](full-recordings.json) · [November trial at five minutes](https://lucronn.github.io/sdcp/#replay-09e4e9d86b3592fc?t=300)

[August released](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-august-released-full-game.mp4) · [August trial](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-august-scouting-trial-full-game.mp4) · [November released](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-november-released-full-game.mp4) · [November trial](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-november-scouting-trial-full-game.mp4)
