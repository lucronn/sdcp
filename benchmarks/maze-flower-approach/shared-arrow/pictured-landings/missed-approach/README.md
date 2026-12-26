# When the maze player turns back

The yellow robot took a step toward a flower. The flower moved too. It was still three steps away, and the trip back to the stairs had grown from four steps to five. At 116.0 seconds both notebooks saw the same picture. The old player pressed Left again. The revised player turned Right. [Watch those two decisions](https://lucronn.github.io/sdcp/#replay-30cf40c40de32ea8?t=2.4)

| On the diagnostic board | Released maze player | Revised player |
| --- | ---: | ---: |
| Moves on floor 14 | 29 | **27** |
| First picture of floor 15 | 117.6 s | **116.8 s** |
| Battery on arrival | 23 | **25** |
| Nutrients on arrival | 25 | 25 |
| First reached 390 points | 118.8 s | **118.0 s** |

Three pairs played two minutes apiece on native Ubuntu 24.04. Each pair had the same seed and opening pictures, and the action audit reproduced all **3,594 decisions**. These are peak scores read from the practice screen. [All pictured measurements](results.json) · [Registered thresholds](registration.md) · [Original Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/51919934510)

| Practice board | Released | Revised | First different input |
| --- | ---: | ---: | --- |
| October 19, 2033, missed approach | 390 | 390 | 116.0 s |
| October 19, 2027, historical pickup board | 300 | 300 | Identical actions |
| October 20, 2033, fresh board | 418 | 418 | Identical actions |

The historical pickup board played out differently this time. Both notebooks collected the last flower at 113.6 seconds, before the final five-second rule began. In a separate replay of the original close call, the revised rule kept all 12 recorded decisions, including the pickup at 116.2 and the ascent at 117.0. The fresh pair reached the same 418-point picture at 114.8. [Historical control and its original picture hashes](historical-pickup.json) · [Earlier control camera](https://github.com/lucronn/sdcp/releases/download/maze-current-deadline/mac-first-october.tar.zst)

## A live chase worth keeping

In a separate 14-second practice pair on Mac, both frozen notebooks had **4.4 seconds left** when they decided to chase a moving flower. It moved twice. Both picked it up at **10.6 seconds** and climbed at **12.6**. All 69 inputs and pictures matched between players. I chose this short clock after seeing the pickup on the longer October 20 recording. It tests the closing rule on a known opportunity. [Watch the successful chase](https://lucronn.github.io/sdcp/#replay-30cf40c40de32ea8?t=15.6) · [Targeted control design](short-control.md) · [Pictured result](short-result.json) · [Original games](https://github.com/lucronn/sdcp/releases/download/maze-missed-approach/mac-14s-flower.tar.gz)

The change tracks one issued arrow. To abandon a chase, the notebook needs the organizer's acknowledgment, a pictured one-square move, one battery spent, the same nutrient count and a visibly moving flower. It compares the remaining time with the walking time it just observed. All 938 installed tests passed on Mac and Ubuntu. The four stock games repeated their scores, and both offline save layouts produced the expected file. The notebook remains experimental. [Planner change](planner.patch) · [Ubuntu suite](ubuntu-tests.txt) · [Four-game comparison](ubuntu-stock.json) · [Notebook and original game recordings](https://github.com/lucronn/sdcp/releases/tag/maze-missed-approach)

## Reproduce the comparison

Download the pictured-landings source archive, the experimental notebook and the Ubuntu evidence files. Use the organizer kit pinned in the [runner inputs](../../../../submission-output/public-roster/hosted-linux/inputs.json). From this directory, the same builder used for the release applies the patch, rebuilds the notebook, compiles the six helpers and runs the installed tests.

```sh
python ../../../../racing-health/racing-side-clearance/release_package.py \
  "$PREVIOUS/practice-source.tar.gz" "$KIT" "$TRIAL" \
  --study . --tests test_missed_approach.py
python restore.py "$ASSETS" "$RECORDS"
python outcomes.py "$RECORDS" "$TRIAL/installed" "$KIT" measured.json
```

`ASSETS` contains the files in [the evidence manifest](archives.json). `TRIAL` and `RECORDS` are new output directories. The restored JPEGs retain the organizer's original encoding. The practice runner replayed both notebooks against every recorded decision and read each score from the displayed game. The film uses crops of those same pictures.
