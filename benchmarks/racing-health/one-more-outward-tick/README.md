# One more outward tick in Off Line

A 50 ms tap on practice road 606925 took a car from 313 to 346 points on its first life. This notebook lets the racer choose the tap while playing. It reuses the car, orange rectangles and scrolling speed it has already read from the screen. When a damaged car plans to move sideways once and then down three times, it checks whether a second sideways move would clear the pictured corner. [Original camera experiment](../two-crashes-on-606925/) · [Participant change](planner.patch)

## What happened

On road 606925 the two drivers reached the same picture at 54.80 seconds. The candidate chose its own extra 50 ms turn. Its first life scored 346 and lasted 61.25 seconds. The selected driver scored 313 and crashed at 55.40. Both completed the clean reference at 680. On all eight new roads, the rule changed zero decisions. The selected practice download remains [maze-reader-before-play](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play). [Side-by-side replay](corner-driver.mp4) · [Qualification checks](measurements.json)

| Road | Selected best / crashes | Candidate best / crashes | Comparable |
| --- | ---: | ---: | --- |
| 606925 | 313 / 2 | 346 / 1 | Yes |
| 259721 | 680 / 0 | 680 / 0 | Yes |
| 520220 | 695 / 0 | 695 / 0 | Yes |
| 523103 | 114 / 5 | 114 / 5 | Yes |
| 344697 | 676 / 0 | 676 / 0 | Yes |
| 664730 | 673 / 0 | 673 / 0 | Yes |
| 862406 | 701 / 0 | 701 / 0 | Yes |
| 680405 | 662 / 0 | 662 / 0 | Yes |
| 210092 | 434 / 4 | 434 / 4 | Yes |
| 515107 | 683 / 0 | 683 / 0 | Yes |

The selected driver missed the frame-8 decision in the original 664730 race. Its opening reply arrived at frame 9. The repeat completed every turn for both notebooks. [Both attempts](archives.json) · [Printed crash scores](scorecards.png)

### Five crashes on road 523103

Both drivers reached 114 points on all five completed lives. The last 20 steering decisions and the scheduled keys for the final 75 ticks repeated across those lives, even though the last camera images differed. Each crash came 21.60 seconds after the previous one. On the first life the planner requested a right turn at 21.60 s. The game scheduled it for 21.80 s, one tick after the crash. This identifies an earlier turn to try. [Compare the five approaches](repeated-approach.json) · [Reproduce from the original recording](repeated_approach.py)

### Image reading on the original road

Reusing the car position and obstacles already measured by the planner produced the same 599 live replies as the standalone version of the rule. It took 604 image decodes instead of 607 and 600 obstacle measurements instead of 601. These are calls counted on one recorded race. [Reader counts and action digest](reader-work.json)

## Registered races

Both drivers get two minutes on each road. Start with the 313-point road and the clean 680-point reference. Use the eight distinct, previously unused six-digit draws from Python `Random(202612232152).randrange(100000,1000000)` in the published order. Alternate which notebook plays first. Each race must return 599 decisions and 2,396 pictures. Keep incomplete pairs and allow one paired repeat per affected road. Check each player's own controls against its camera and both cameras up to the first changed turn. [Frozen notebooks](builds.json) · [All ten road seeds](courses.json)

For the target, require a first life of at least 346 points, a later first crash than 55.40 seconds or a clean finish, and at most one crash. The clean reference must stay at 680 with zero crashes. On the eight new roads, require no individual loss in best-life score or increase in crashes, plus a score gain or fewer crashes on at least one road where the rule changes play. A positive result moves the candidate to the standard games and save checks before changing the practice download. [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play)

## Reproduce the races

An extra check covered the sixteen previously published refill roads. The selected driver reproduced all 9,584 archived replies. The corner rule found zero matching pictures there. These are archived observations used to check how often the situation occurs. [Per-road matches](archive-corners.json) · [Original sixteen roads](https://github.com/lucronn/sdcp/releases/tag/racing-paired-refill-route)

Use Python 3.12, a C compiler, libjpeg, zstd and the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). The verifier restores one paired recording at a time. It rebuilds both notebooks, checks every picture and move against the original native audit and traces when the candidate changes a turn on each camera. The registered comparison checks the new camera openings against [195 previous layout hashes](earlier-layouts.json).

```sh
mkdir -p /tmp/outward-racer/archives
python ../../submission-output/public-roster/hosted-linux/prepare.py /tmp/outward-racer/stage --release-file release.json
gh release download maze-reader-before-play -R lucronn/sdcp -p practice-source.tar.gz --dir /tmp/outward-racer
gh release download racing-outward-corner -R lucronn/sdcp -p '*.tar.zst' --dir /tmp/outward-racer/archives
python corner_results.py /tmp/outward-racer/archives /tmp/outward-racer/practice-source.tar.gz /tmp/outward-racer/stage/kit
python scorecards.py /tmp/outward-racer/archives
python repeated_approach.py /tmp/outward-racer/archives
python reader_work.py /tmp/outward-racer/archives /tmp/outward-racer/practice-source.tar.gz /tmp/outward-racer/stage/kit
```

The earlier sixteen-road check can be reproduced separately with its original control captures.

```sh
gh release download racing-paired-refill-route -R lucronn/sdcp -p 'pair*.tar.zst' --dir /tmp/outward-racer/refill-archives
python archive_corners.py /tmp/outward-racer/refill-archives /tmp/outward-racer/stage/source /tmp/outward-racer/stage/kit > /tmp/outward-racer/refill-corners.json
diff archive-corners.json /tmp/outward-racer/refill-corners.json
```
