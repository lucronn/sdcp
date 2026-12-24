# Replaying the steering the notebook actually saw

The practice camera already saved the JPEGs and held keys. A contestant also sees which inputs are scheduled next. I changed the ordinary recorder to preserve that information, the earlier pictures the organizer sometimes supplies, the remaining time and the current tool descriptions. Each rebuilt request must match the bytes of the original organizer message before it can be sent to the notebook. The pictures stay in the existing camera directory. [Recorder](../../unfamiliar-paddle/play.py) · [Replay command](../../unfamiliar-paddle/camera_replay.py) · [Registered test](registration.md)

On the same 149 racing turns, keeping the queued keys reproduced **149 of 149** original steering replies. Removing just that field reproduced **115 of 149**. At 3.8 seconds an Up input was already scheduled. With the queue visible, the notebook asked to steer up for four ticks. Without it, the notebook asked to wait one tick, then steer up for three. Each tick is 50 ms. The diagnostic uses the original pictures after the first difference, so its later replies describe decisions on that fixed recording. [Watch the actual steering queue at frame 76](https://lucronn.github.io/sdcp/#replay-9e2986b03922064c) · [Full per-turn traces](https://github.com/lucronn/sdcp/releases/tag/mixed-camera-replay)

## Eight games with one notebook

The fresh Mac circuit took **371.5 s** to play. A fresh notebook server replayed all **1,192 controls in 5.8 s**, including startup and shutdown. Each of the eight Mac games drew 600 frames and delivered 596 pictures across its 149 scheduled decisions. The game rendering, original input receipts and score records come from the native run. The replay calls the same organizer prediction endpoint on the saved observations. Each reported wall time comes from one complete invocation on that host. [Mac timing and comparisons](replays-mac.json) · [Native clock and frame counts](coverage-mac.json)

| Mac episode | Original camera frames | Controls matched in full replay | Controls matched after clearing the queue |
| --- | ---: | ---: | ---: |
| memory hard | 596 | 149/149 | 149/149 |
| off line | 596 | 149/149 | 115/149 |
| memory easy | 596 | 149/149 | 149/149 |
| blarglike | 596 | 149/149 | 149/149 |
| columns | 596 | 149/149 | 149/149 |
| cavebots | 596 | 149/149 | 149/149 |
| asteroid capitalist | 596 | 149/149 | 149/149 |
| warehouse | 596 | 149/149 | 149/149 |

The warehouse-reader notebook matched 1,192 of 1,192 controls on these same pictures. The selected notebook first diverged on memory hard at frame 4. The recorded player clicked the menu and the selected notebook waited. Its comparison stopped there. Against the earlier live Mac circuit, the fresh driver repeated all 1,192 controls. Two of 4,768 camera frames differed, one in Easy memory and one in Connect Four. The selected practice notebook is still one-new-light. [Earlier live comparison](earlier-mac.json) · [Practice selection](../../four-color-memory/one-new-light/selection/) · [Frozen notebooks](../releases.json) · [Warehouse reader](../../crate-pushing/wall-scanlines/)

## A late turn on Linux

On a fresh Ubuntu race the organizer’s recent-frame lists contained 592 pictures. The organizer missed the decision at frame 8 and supplied frames 5–8 as history when it called the player at frame 12. The complete camera retained all **596 pictures and 148 actual decisions**. A fresh Linux notebook repeated **148/148** replies in **2.6 s**. The native run took 49.5 s. Clearing the queue matched 115/148. A fresh Mac server then reproduced all 148 original Linux replies and their wire digests. [Ubuntu native run](https://github.com/lucronn/sdcp/actions/runs/51678176328) · [History frames and the missed decision](coverage-ubuntu.json) · [Both hosts’ replay records](replays-ubuntu.json)

## Disk cost beside the existing pictures

The eight Mac camera directories already held 280.5 MB of JPEGs. Keeping an additional compressed stream of every full request would add **94.74 MB**. Saving the fields and image references needed to rebuild those same requests added **1.18 MB**. That is **98.8% less extra storage**, or **24.9% less for the camera, index and replay data together**. These are logical file sizes before filesystem allocation and cross-recording sharing. I used the earlier recorder’s Zstandard level and 64 MiB window per game, decompressed each baseline and checked the complete byte stream. [Mac measurement](storage-mac.json) · [Ubuntu race](storage-ubuntu.json) · [Measurement code](storage.py)

The new Mac release reuses 2,312 identical JPEG files from the earlier published Mac recording. Its delta contains the live capture’s own request indices, clocks and receipts plus any new pictures. The Ubuntu race is self-contained. [Archive sizes and checksums](archives.json) · [Original Mac camera release](https://github.com/lucronn/sdcp/releases/tag/mixed-practice-roster)

## Reproduce

Use Python 3.12, [the organizer environment](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), its public SDK, the source and notebook from [visible-click-response](https://github.com/lucronn/sdcp/releases/tag/visible-click-response), and the three camera archives. Put `mac.tar.gz` from the earlier mixed roster, and `mac-context.tar.gz` and `ubuntu-race.tar.gz` from this release in the same directory. From this benchmark directory, run the command below to restore the archives and verify both variants through fresh notebook servers. The check compares every sorted action record and request digest and reports the first difference. [Verification code](verify.py) · [Experimental recordings](https://github.com/lucronn/sdcp/releases/tag/mixed-camera-replay) · [Issue 217](https://github.com/lucronn/sdcp/issues/217)

```sh
python verify.py ARCHIVE_DIRECTORY EXTRACTED_PRACTICE_SOURCE ORGANIZER_SDK sdcp-contest.ipynb
```
