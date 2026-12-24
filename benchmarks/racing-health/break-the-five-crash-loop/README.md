# An earlier turn on the five-crash road

On practice road 523103 the selected notebook repeated its last 20 steering decisions before each of five crashes. Each life ended at 114 points. The driver requested a right turn that was due one tick after impact. [Five recorded approaches](../one-more-outward-tick/repeated-approach.json)

The driver already turns away from an orange edge grazing a descending car. The candidate also handles a square that overlaps the car by up to one lateral step when its visible fill is half or less. It projects the moves the game already accepted and checks the space the sideways move would occupy. A blocked escape, conflicting directions or unconfirmed scrolling leaves the original move in place. The tested change is three lines in the selected participant. [Driver patch](planner.patch) · [Notebook identities](builds.json)

## Results

The current driver crashed at 21.75 seconds on its first life. The candidate saw the shallow overlap at 21.40 and chose a right tap instead of the first down tap. Its first life ended at 27.25 seconds with 143 points. It restarted, used the edge rule again and reached 501 by the two-minute limit. That gave the candidate 644 points across both lives. The selected driver earned 635 across six lives and crashed five times. [Watch the comparison](earlier-escape.mp4) · [First-life pictures, controls and score checks](measurements.json)

| Practice road | Selected best / crashes | Earlier turn best / crashes |
| --- | ---: | ---: |
| 523103 | 114 / 5 | 501 / 1 |
| 210092 | 434 / 4 | 434 / 4 |
| 259721 | 680 / 0 | 680 / 0 |
| 572279 | 327 / 1 | 327 / 1 |
| 564982 | 680 / 0 | 680 / 0 |
| 759951 | 247 / 6 | 247 / 6 |
| 816030 | 405 / 1 | 405 / 1 |
| 896289 | 688 / 0 | 688 / 0 |
| 282143 | 688 / 0 | 688 / 0 |
| 370766 | 696 / 0 | 696 / 0 |
| 567184 | 679 / 0 | 679 / 0 |

All 22 Ubuntu races returned 599 decisions and 2,396 pictures each. The eight new roads differed from the 203 previously recorded opening layouts. The notebooks made the same 4,792 moves and received the same 19,168 pictures on those eight. The selected notebook remains [maze-reader-before-play](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play). In a separate replay of ten prior roads, the only changed requests were the five approaches on road 523103. [Ten prior cameras](history.json) · [Printed crash cards](scorecards.png)

## The earlier fork in the road

On the same practice seed the unchanged Mac driver reached 666 points without a crash. Its first 98 decisions matched the Ubuntu control. At 19.80 seconds both saw the car in the same position and measured the same three orange boxes. The health reader counted six blue rows on Ubuntu and seven on the Mac. The selected driver requested left on Ubuntu and right on the Mac. Exchanging the eleven differing health pixels reversed both choices in offline replay. Exchanging all other pixels preserved each original choice. [Magnified camera pixels](first-turn/eleven-pixels.png) · [Pixel exchanges](mac-evidence.json)

A separate Ubuntu entrant took the Mac’s right turn on the registered picture only. It finished at 670 with zero crashes. The independent replay found exactly one substitution among 599 requests. It agreed with the Mac’s actual controls until 38.00 seconds, when the trajectories differed again. [Single-turn experiment](first-turn/) · [All original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-shallow-escape)

Both Mac notebooks made the same 599 decisions on the same 2,396 pictures. The Mac capture retained each of its 2,389 distinct JPEGs once. None of those JPEGs matched a complete Ubuntu JPEG byte for byte. The archive includes the original Mac control logs and all 18,284,975 bytes of distinct camera JPEGs before compression. Rebuilding both audits from that archive reproduced both 666-point finishes. [Mac archive identity and reconstruction](mac-evidence.json)

## Registered comparison

Both notebooks race for two minutes on the five-crash road, the four-crash road 210092, the clean 680-point road 259721 and eight new roads. The fresh seeds are distinct six-digit draws from Python `Random(202612242110)` excluding prior road registrations. The roles alternate which runs first. A comparable race needs all 599 decisions and 2,396 pictures plus a matched camera and control prefix through the first change. Keep incomplete recordings and allow one paired repeat per affected road. [Roads and run order](courses.json)

Require a later first crash and a first-life score above 114 on the target, with fewer than five crashes during the full two minutes. On each other road, protect the selected best-life score and crash count. Keep 680 and zero crashes on the clean reference. Require a higher score or fewer crashes on at least one new road with a verified steering change. A candidate passing all checks must also pass the standard practice games and notebook save checks before selection. [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play)

## Reproduce

Use Python 3.12, the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C compiler, libjpeg, zstd and FFmpeg. Run from this directory.

```sh
mkdir -p /tmp/shallow-race/archives
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/shallow-race/stage --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/shallow-race
gh release download racing-shallow-escape -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/shallow-race/archives
python measure.py /tmp/shallow-race/archives /tmp/shallow-race/practice-source.tar.gz /tmp/shallow-race/stage/kit
python ../one-more-outward-tick/scorecards.py /tmp/shallow-race/archives --study .
python mac_evidence.py /tmp/shallow-race/archives /tmp/shallow-race/practice-source.tar.gz /tmp/shallow-race/stage/kit
python first-turn/verify_turn.py /tmp/shallow-race/archives /tmp/shallow-race/practice-source.tar.gz /tmp/shallow-race/stage/kit
python replay.py /tmp/shallow-race/archives /tmp/shallow-race/replay.mp4
```

The earlier ten-road camera check uses its own public archives.

```sh
gh release download racing-outward-corner -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/shallow-race/earlier
python history.py /tmp/shallow-race/earlier /tmp/shallow-race/practice-source.tar.gz /tmp/shallow-race/stage/kit
```
