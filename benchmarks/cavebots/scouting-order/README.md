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
