# Seven racing masks from one picture

The Off Line player distinguishes the car, stripe, obstacles and pickups using seven black-and-white masks. The installed notebook first labels each RGB pixel and translates those labels into seven images. This trial writes the masks into one allocation and gives Pillow a view of each. The thresholds and steering code are identical. [Source changes](planes.patch) · [Registered release criteria](https://github.com/lucronn/sdcp/issues/61)

| Recorded race | Installed CPU per pass | Trial CPU per pass | Decision pictures |
| --- | ---: | ---: | ---: |
| Mac | 427 ms | 366 ms | 449 |
| Linux VM | 1,199 ms | 1,435 ms | 448 |

These are medians of five warmed passes per player. The timer covers the complete decision from the organizer packet in memory through the returned action. All 6,279 masks and all 897 choices matched across the two recordings. Both project suites passed 382 tests. A separate test checked all 16,777,216 RGB colors against independently calculated predicates. The trial missed the registered 8% CPU saving on Linux, so I kept the installed player. [Recorded inputs](../orange-motion/races.tar.xz) · [Mac samples](mac-timing.json) · [Linux samples](linux-timing.json) · [Release check](qualification.json)

| Fresh 45-second race | Displayed points, installed / trial | Median live reply, installed / trial |
| --- | ---: | ---: |
| Mac | 259 / 259 | 3.31 / 3.47 ms |
| Linux VM | 261 / 261 | 9.87 / 8.87 ms |

Within each pair all 224 pictures and commands matched. All four races returned every scheduled reply with zero errors, refusals or drops. The organizer returned a null practice score. The points above come from the counters in the original JPEGs. [Four full race records](races.tar.xz) · [Checked results](results.json)

## What slowed down on Linux

I pinned two player processes to the same virtual CPU and alternated which player went first on every frame. Over five passes, the mask stage fell from **213 to 77 ms** per race. The **whole decision path rose from 1,031 to 1,129 ms**. The installed process recorded 3 minor page faults during the measured calls. The trial recorded 12,483. Minor page faults can occur when the operating system maps memory that is already available. [Paired timings and fault counts](paired-linux.json)

I then made one change. I copied each mask into its own byte buffer before returning it to Pillow. On the same recording, that version used less CPU in all five comparisons. The median complete pass fell from **1,344 to 1,218 ms**, and the two processes recorded 2 and 3 minor faults. This follow-up used the pictures that exposed the problem. The follow-up passed on a different race and is now installed on both hosts. [Follow-up samples](paired-detached.json) · [Independent qualification and installation](owned/)

## Reproduce

From this directory, run the following with Python 3.12+, a C compiler, NumPy, Pillow and Polars. Adding `--sdk /path/to/organizer/dataset` to the first command also replays the requested actions from the public packets.

```sh
python verify.py > /tmp/racing-color-planes.json
diff -u results.json /tmp/racing-color-planes.json
python qualify.py
```

[Measurement code](measure.py) · [Frame-paired Linux measurement](paired.py) · [Exhaustive color check](test_planes.py) · [Frozen candidate notebook](candidate.ipynb)
