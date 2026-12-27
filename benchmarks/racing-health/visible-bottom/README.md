# Three frames and one point

I changed where the driver measures the blue health bar on a damaged car. On one of three unseen roads it scored **2,227 instead of 2,226**. All four other pairs tied. Both notebooks crashed at the same times. The trial passed the registered practice test and the private save check. I selected [visible-racing-bottom](https://github.com/lucronn/sdcp/releases/tag/visible-racing-bottom) for the contest. [Watch the 19-second race comparison](../../../media/practice-demos/racing-visible-bottom/one-point.mp4) · [Recording measurements](one-point.json) · [Test registered before play](protocol.md) · [Decision](results/qualification.json)

| Original at 381.15 seconds | Trial at 381.15 seconds |
| --- | --- |
| ![Original finish showing 2,226 points](results/a/selected-7623.jpg) | ![Trial finish showing 2,227 points](results/a/trial-7623.jpg) |

On road A the first 385 commands matched. At 77.20 seconds both drivers saw 453 points. The original waited. The trial steered left and gave up three frames on the green line. It got those back, then built a net lead of three frames by 134.40 seconds. That amounts to 0.15 seconds of extra scoring time. Both cars crashed on frame 7,623. Each had another run during the remaining time. Both ended on 1,264. [All twelve intervals](results/a/stripe-difference.json) · [Film source](one_point.py)

## Five pairs on Ubuntu

Each pair shows the previous release first and the newly selected trial second. Points are the best visible score in ten minutes of public SDK practice. Green frames count the whole recording, including restarts. Each game supplied 2,999 decisions and 11,996 pictures. Roads A, B and C were new to this test.

| Course | Peak points | Green frames | Crashes | Different commands |
| --- | ---: | ---: | ---: | ---: |
| [Known road · 1758902611](results/crash/stripe-difference.json) | 1,908 / 1,908 | 11,230 / 11,258 | 1 / 1 | 251 |
| [Stock](results/stock/stripe-difference.json) | 3,530 / 3,530 | 11,745 / 11,745 | 0 / 0 | 0 |
| [A · 3267703963](results/a/stripe-difference.json) | 2,226 / 2,227 | 11,614 / 11,617 | 1 / 1 | 48 |
| [B · 994059351](results/b/stripe-difference.json) | 3,090 / 3,090 | 11,459 / 11,459 | 1 / 1 | 2 |
| [C · 4198654861](results/c/stripe-difference.json) | 2,766 / 2,766 | 11,363 / 11,363 | 1 / 1 | 0 |

The original practice logs and all-picture checks agreed on every peak. The practice reader checked 14 extra pictures between decisions. The native runner recorded all 29,990 replies, 29,980 subsequent receipts and zero input timeouts. Each notebook replayed every command from its own recordings. All 119,960 pictures passed the archive checks. [First attempts](https://github.com/lucronn/sdcp/actions/runs/52076169375) · [Recordings and selected notebook](https://github.com/lucronn/sdcp/releases/tag/visible-racing-bottom) · [Selection code](verify.py)

The three other public games matched on every command, decision picture and score. Blarglike scored 15, Cavebots 29 and Asteroid Capitalist 540. These checks cover 447 decisions per notebook. A separate eight-game replay matched on another 1,192 inputs. [Live controls](results/starters/) · [Mixed replay](mixed.json) · [Reader, 1,016 tests and original experiments](camera.md)

## The notebook Kaggle sent back

Kaggle completed private version 1 on CPU with Internet disabled. I compared all 31 source cells and checked the seven compiled libraries. The saved file contained the expected placeholder row. I replayed the actual download on the Mac. It reproduced all 14,995 racing commands and 447 commands from the other games. The selected release also matched all 298 commands from the two earlier Color Hunter wins. [Public selection](selection.json) · [Kaggle receipt](hosted.json) · [Returned notebook replay](returned-replay.json) · [Two color games](color-check.json)

The development player contains separate work on other games. I applied the same racing change there, ran 998 tests and reproduced the same 15,442 commands. The public release comes from the 1,016-test package used in the paired races. [Development build](development.json) · [Development replay](development-replay.json) · [Published package](package.json) · [Release issue](https://github.com/lucronn/sdcp/issues/310)

To verify the returned copy using the public download, set `BOOK` to the selected notebook and use the [reader and kit below](#reproduce-the-checks). The reconstruction must match Kaggle’s returned byte count and SHA-256 before play. The command downloads the eight paired archives, validates all original requests, starts a fresh local SDK participant per game and checks every action and the combined digests. [Replay code](replay_release.py)

```sh
python3 -B replay_release.py "$BOOK" "$READER" "$KIT" --restore > returned-check.json
cmp returned-replay.json returned-check.json
```

## Four fresh games

I ran the public download and the copy Kaggle returned on the same Mac. Each played four 30-second games with the same seeds. All **596 decision pictures and 596 commands** matched, along with the four practice results. Each game had 149 commands and 148 later observations carrying receipts. All **592 confirmed commands** took effect on the same frames in both runs. The arrival and counted receipt frames matched on **590 of 592**.

Both differences were Down presses in Blarglike. For the decision at frame 112, the public copy's reply arrived at frame 114 and the returned copy's at 113. Both took effect at 116. For the decision at 224, both replies arrived at 225. The organizer counted the public copy's reply at 226 and the returned copy's at 225. Both took effect at 228. The strict timing comparison passed three games and failed Blarglike.

I ran Blarglike again, this time starting the second copy after the first finished. All 149 pictures and actions matched the original run for each copy. Both still scored nine points. Five replies arrived one frame apart, all at different points from the first pair. All 148 confirmed commands took effect on matching frames. [Every difference and the local response times](delivery.json) · [Original run archives](entry-archives.json)

### Three Ubuntu runs

The [first Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52079575638) completed **596 of 596** decisions. Both SDK layouts built the same seven libraries as the hosted notebook. I checked the names against the selected package and tried two altered copies of the save records. The checker rejected both a missing library and a substituted name that kept the count at seven.

The public download made identical moves on Ubuntu and Mac throughout Off Line, Blarglike and Cavebots. In Asteroid Capitalist they first differed at frame 272. Both aimed at the same four locations. The Mac pressed S and Ubuntu pressed D. The Mac earned 590 dollars in the game and Ubuntu earned 570. Only three of the 596 decision pictures across the four games had identical JPEG bytes on both hosts.

The first archive left out the maze score picture. I [fixed the recording list](https://github.com/lucronn/sdcp/commit/f259e003) and [ran it again](https://github.com/lucronn/sdcp/actions/runs/52080006543). The saved picture has the exact SHA-256 recorded in both runs. The checker supplies it to the first run in a temporary directory after verifying that digest.

The second run answered **594 of 596** scheduled decisions. It took 428 ms to return the first Space press, up from 14 ms on the same frame. In the first run that reply arrived at frame 5 and took effect at 8. In the second it arrived at 13 and took effect at 16. Decisions 8 and 12 were missing. The racing score fell from 168 to 165. The other three games reproduced all 447 moves and pictures. Both runs recorded zero input timeouts. The [practice workflow](https://github.com/lucronn/sdcp/commit/11a920ea) now reports missing frames separately.

The [third Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52080837062) used the new summary. The opening reply took 30 ms, arrived at frame 5 and took effect at 8. All 596 commands and decision pictures matched the first run. The racing score returned to 168. The cause of the 428 ms delay is still open.

I missed a clock attached to the next observation in the middle run. Frame 16 recorded the reply to frame 4. It took 1.891 ms to prepare the request, 2.270 ms to reach the player, 423.005 ms inside the callback and 0.787 ms to return. The callback thread used 10.964 ms of CPU. The clock leaves 412.041 ms inside the callback unexplained. The workflow now checks the session, command receipt and timestamps before reporting the split. [Measured stages](gap-clocks.json) · [Timing check](../../submission-output/selected-notebook/report.py)

The local response time starts when the gateway prepares a request and ends when it gets the notebook’s reply. One frame is 50 ms of game time. I previously used the organizer's `run_frame` as the execution frame. It counts the frames simulated when the reply arrived. The organizer uses the later of that count and its full-speed clock as `received_frame`. The reply takes effect at the first four-frame grid point strictly after that, recorded as `previous.frame`.

In [delivery.json](delivery.json), `first_run_frame`, `first_received_frame` and `first_execution` give the three frame numbers for the first Ubuntu reply in each game. The `arrival_frames` and `execution_frames` tables count replies by frames elapsed since the decision. Of 3,254 receipts across all four archives, 3,253 show the reply took effect four frames after the decision. The delayed Space press took 12 frames.

I checked private version 1 with the Kaggle client. The client prepared a request for `submission.parquet` and stopped before sending. The ordinary save contains a placeholder score of zero. [Submission rehearsal](handoff.json)

To recheck the recorded games, run these commands here with Python 3.12. The checker verifies all four ZIP digests, reads the original clocks, picture hashes and output records, and prints the measured differences. The field `mac_all_receipts_and_decisions_match` records the strict result.

```sh
gh release download visible-racing-bottom -R lucronn/sdcp -p mac-entry.zip -p first-ubuntu-entry.zip -p ubuntu-entry.zip -p summary-ubuntu-entry.zip
uv run --no-project --with pyarrow --with polars python -B check_delivery.py mac-entry.zip first-ubuntu-entry.zip ubuntu-entry.zip summary-ubuntu-entry.zip > check.json
cmp delivery.json check.json
```

To recover the earlier reply clock from the unmodified second archive, set `SOURCE` to the directory extracted from this release’s [practice source](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/practice-source.tar.gz).

```sh
unzip -q ubuntu-entry.zip -d repeat
PYTHONPATH="$SOURCE" uv run --no-project --with polars python -B ../../submission-output/selected-notebook/report.py repeat/circuit --saves repeat/saves --selection repeat/release.json --check repeat/report.json --gap-clocks clocks.json
cmp gap-clocks.json clocks.json
```

To repeat the account check, set `BUNDLE` to the private staging directory containing this notebook and its Kaggle metadata.

```sh
uv run --no-project --with kaggle==2.2.6 --with pyarrow --with polars python ../../submission-output/first-ranked-entry/qualify.py "$BUNDLE" --evidence .
```

## Offline notebook check

I captured the notebook that Kaggle CLI 2.2.6 prepared for upload using the project's offline check. The 935,972-byte notebook preserved all 31 cells. On Mac, IPython ran those cells in order with the public SDK pointed at a temporary working directory. The entry point built all seven helpers and wrote the expected one-row placeholder. The client's copy replayed **15,442 of 15,442** original decisions across the five trial races and three other games. [Results by game](offline.json) · [Serializer](../../submission-output/kaggle-save/check_upload.py) · [Output check](../../submission-output/kaggle-save/run_save.py)

To reproduce the replay, pass the trial package hash, release tag and byte count to the serializer's `capture` function with the [private CPU settings](../../submission-output/kaggle-save/stage.py). Save the returned bytes as `upload.ipynb`. Extract each entire paired archive, including the shared pictures. Run [camera_replay.py](../../unfamiliar-paddle/camera_replay.py) with the extracted `trial/GAME` folder, `upload.ipynb`, a fresh output directory, `--official "$KIT"` and `--practice-source "$READER"`. Each comparison must report `matched` with 2,999 controls per race or 149 per other game. Each digest in the report covers successive UTF-8 lines of compact, key-sorted JSON containing the original request hash and the parsed action as a two-element array.

## Where the computers disagreed

I ran both notebooks again on the Mac for 336 seconds on the known road. I compared each run with the first 1,679 commands from the same notebook on Ubuntu. Both Mac runs had 1,678 subsequent receipts and zero timeouts. The opening pictures at 3.2 seconds matched the ones in the film byte for byte. [Watch the 25-second comparison](../../../media/practice-demos/racing-visible-bottom/two-pixels.mp4) · [Film sources](film.json) · [Mac recording](mac-archive.json) · [Comparison](hosts.json)

| Same notebook on two computers | First disagreement | Matching commands | Matching score readings | Mac peak |
| --- | ---: | ---: | ---: | ---: |
| Previous release | 3.20 s, command 16 | 1,221 | 159 | 1,900 |
| Trial | 6.60 s, command 33 | 1,281 | 93 | 1,902 |

The trial kept both computers steering together for 32 commands, up from 15. They agreed 60 more times in total. Matching the exact score at the same instant became less frequent. On Ubuntu both drivers reached 1,908 and crashed at 335.30 seconds. The score reader left the crash card blank in both logs. The [original card](results/crash/frame-6706.jpg) shows 1,908 and has the same hash in both recordings. All 28 extra green frames came after the restart, when the trial reached 1,478 and the previous driver reached 1,469 in the last picture. [Turn by turn](results/crash/stripe-difference.json)

## What happened at 6.60 seconds

![Both detectors with the 14 affected pixels marked on the car](next/new-turn.png)

Both score counters read 30. The Ubuntu detector missed 14 interior pixels along one row. It placed the center one row higher and pressed Up for one tick after waiting three. The Mac waited for the whole turn. I replayed the shared history and swapped one input at a time. Swapping the vertical position reversed both decisions. Swapping health alone preserved each decision. [Mac picture](next/mac-132.jpg) · [Ubuntu picture](next/ubuntu-132.jpg) · [Recorded interventions](next/next-turn.json)

I tested a second idea on stored pictures. If both sides of the car and the rest of its square outline are clear, the reader can locate the center even with a gap inside. It checks a 20 × 20 area around the first estimate. A vertical correction alone left 31 patterns one column off. Checking both axes put the center at (128, 160) and the fill at 22 of 143 for every one of the 16,384 possible patterns per picture. Both original pictures then produced a wait. The rule declined all nine incomplete or ambiguous examples. [Code](seam.py) · [32,768 readings](next/seam.json)

Across six earlier recordings the rule accepted 3,196 of 17,649 detections, moved 99 centers and changed ten commands. The original full-size pictures supported independent measurements for 29 of the 99. All 29 landed on the measured center. Each required allowing a width of 30 or 34 source pixels alongside 32, with a fixed height of 32. The other 70 positions are unverified. This second idea has only run on stored pictures. [Six-camera audit](seam-audit.json) · [How the original pictures were measured](../pictured-car-center/outline.py)

## Reproduce the checks

Use the [trial build instructions](camera.md#repeat-the-measurements), the [common practice reader](../stripe-followup/finish.md#reproduce-the-check) and the public organizer kit. Set `READER` to the patched practice source, `KIT` to the organizer kit and `SELECTED` to the installed previous package, faint-piece-colors. Set `MAC` to the directory containing the two folders extracted from [mac-openings.tar.gz](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/mac-openings.tar.gz). Each Mac folder includes the complete command log, peak picture and first 60 decision pictures. The Ubuntu archives include every supplied camera picture. Run these commands here with Python 3.12 and FFmpeg available.

```sh
python3 -B verify.py results --recheck "$READER" "$KIT"
python3 -B one_point.py "$READER" "$KIT" one-point.mp4
python3 -B hosts.py "$MAC" "$READER" "$KIT" results/crash
python3 -B film.py "$MAC" "$SELECTED" "$KIT" demo.mp4
python3 -B next_turn.py "$MAC/mac-trial" build/installed "$KIT" results/crash reproduced
python3 -B seam.py reproduced build/installed "$KIT" reproduced/next-turn.json
python3 -B seam_audit.py "$SELECTED" build/installed "$KIT"
```
