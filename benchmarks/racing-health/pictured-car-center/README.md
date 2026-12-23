# Two pixels moved the car

At 12.6 seconds on road F the car filled rows **164 through 179** on both cameras. Two pixels inside the Linux car fell outside a color threshold. The released driver placed its center at row **171** on Linux and **172** on Mac. Its health estimate also changed. Exchanging just the vertical coordinate reversed the steering on both pictures. Exchanging health, obstacles, pickups, the scoring stripe or speed individually had no effect. [Watch the 21-second comparison](pictured-car-center.mp4#t=4.5) · [Actual readings and single-variable replays](release-reading.json)

I changed the reader to find the top and bottom of the visible square. It checks five columns through the car, requires a continuous 16-row band with real background above and below, and keeps its previous estimate where there is no clear edge. Both cameras now give row **172**, the same health estimate and the same four commands. [New readings](trial-reading.json) · [Reader change](planner.patch) · [Reproduce the diagnosis](diagnose.py)

## An independent check on archived pictures

I checked the original 640-pixel camera pictures with a separate reader. It measures each edge on eleven parallel lines and requires eight to agree. The candidate sees a downsampled 256-pixel board and uses five columns. Of 5,013 distinct pictures from the previous seven Linux pairs, 3,615 showed enough of the outline to check the vertical coordinate. The old reader missed by one row **67** times. The trial missed **36**. It corrected 31 readings and made none worse among the checked pictures. [Counts, including the stricter 216-picture subset](outline.json) · [Independent native-resolution reader](outline.py)

All three new tests and the 706 existing tests passed with the frozen trial. The first draft had allowed a refinement to cross the top of the car reader's lower-half panel. I fixed it before any Linux game began. [Test output](installed-tests.txt) · [Edge fixtures](test_center.py) · [Registered selection criteria and run order](registration.md)

## Seven paired races

The trial scored **478** on the problem road and crashed twice. The released driver scored **575** and crashed once. The trial also missed the frame-8 decision, so those two attempts had different early input schedules. I kept the released notebook. Both new roads tied. [Seven scorecards and selection](results.json) · [Original result cards](result-cards.png) · [First attempts](https://github.com/lucronn/sdcp/actions/runs/51264518249)

| Linux road | Time | Best score, current → trial | Crashes, current → trial |
| --- | ---: | ---: | ---: |
| F | 120 s | 575 → 478 | 1 → 2 |
| E | 120 s | 679 → 679 | 0 → 0 |
| K | 120 s | 379 → 379 | 1 → 1 |
| L | 120 s | 661 → 662 | 0 → 0 |
| Standard | 30 s | 171 → 171 | 0 → 0 |
| M · new | 120 s | 656 → 656 | 0 → 0 |
| N · new | 120 s | 663 → 663 | 0 → 0 |

Points are the highest score pictured in one life. The public practice organizer returned a blank raw racing score and saved 0.0. All 7,485 commands actually delivered in these fourteen games were reproduced independently. Thirteen games received every scheduled decision. [Measured decisions](results.json) · [Both Mac and Linux F clocks](cross-hosts.json) · [Capture archive checksums](archives.json)

I also gave the trial the released driver's exact camera requests and queued controls on all seven roads. Only **7 of 3,743** decisions changed. Five were on F, one on L and one on M. [Changed frames](same-requests.json) · [Replay the comparison](same_requests.py)

On the Mac F course the current driver scored 342 and the trial scored 337. Both crashed three times and received all 599 decisions. The live trial's first Mac/Linux discrepancy was a missing decision at 0.4 seconds on Linux. The camera exchange at 12.6 seconds above isolates a reader difference on previously saved requests. [Compare the two live timelines](cross-hosts.json) · [Archived source pictures](https://github.com/lucronn/sdcp/releases/tag/pictured-car-center)

I ran the registered F pair once more. **Both drivers received all 599 decisions.** The release scored **575 with one crash**. The trial scored **479 with two**. With complete clocks the corrected trial gave the same first 63 commands on Linux and Mac, then diverged on the next request at 12.8 seconds. [Supplemental results](f-repeat.json) · [Independent Linux job](https://github.com/lucronn/sdcp/actions/runs/51265634167)

## Why the next turn differed

At 12.8 seconds the Mac and Linux drivers saw the same car position, health and road speed. The score counter showed a blue **67**. The drivers counted parts of those digits as health refills. All 31 pixels that differed between their refill maps lay inside the “67”. Exchanging just those pixels made the Mac driver turn left one frame later and the Linux driver one frame earlier. Exchanging the rest of the refill map left both plans unchanged. [See the two camera pictures and the 31 pixels](score-digits.png) · [Reproduce the steering change](score-ink.json) · [Follow the next trial](https://github.com/lucronn/sdcp/issues/154)

To repeat the archive check, install the repository's pinned [practice requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) with Python 3.12, a C compiler, libjpeg, patch and zstd. Then run the verifier in a fresh directory.

```sh
python benchmarks/racing-health/pictured-car-center/verify_archive.py /tmp/sdcp-pictured-center
python benchmarks/racing-health/pictured-car-center/score_ink.py /tmp/sdcp-pictured-center
```
