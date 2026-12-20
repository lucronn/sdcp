# The same 128 moves with less CPU

I gave two builds of the maze player the same Linux recording. Both returned all 128 original moves. With the exact board filter, choosing those moves used **28% less CPU on Mac** and **38% less on Linux**. The new reader checks which source pixels changed and repeats the resize only for the affected parts of the board. [Filter implementation](../../../maze-exact-reuse/maze_filter.c) · [Frozen notebooks and changed source hashes](identity.json)

[![Replay of the maze player resizing 471 of 14,400 strips on frame 512](frame-512.jpg)](https://github.com/lucronn/sdcp/releases/download/maze-reader-replay/maze-reader.mp4)

The **26-second replay** follows the original decisions at game speed. The left panel shows the full normalized board. Orange on the right marks output strips whose contributing source pixels changed. On the previously late move, the filter resized **471 of 14,400 strips**. Every new scene still starts from its actual JPEG. [Download the MP4](https://github.com/lucronn/sdcp/releases/download/maze-reader-replay/maze-reader.mp4) · [Actual filter calls](filter-calls.json) · [Strip counts by frame](frame-work.json) · [Video checksum](movie-file.json)

![Seven pairs of measurements for the original and revised readers on Mac and Linux](callback-cpu.png)

Each line is a pair of fresh processes. The percentage is the median of seven paired reductions. The revised player used less CPU in six of seven Mac pairs and all seven Linux pairs. Linux used a median of 1,464 ms with the original reader and 907 ms with the new reader. On the move that had been late in live play, CPU fell from 13.1 to 8.5 ms in replay. [Checked timings](measurements.json) · [Mac pairs](mac-pairs.json.gz) · [Linux pairs](linux-pairs.json.gz)

Every byte of each 720 × 480 RGB board matched an independent Pillow resize, including the full board sent to the tile reader. The two notebooks also matched on tile levels, cells and displayed counters. Both hosts passed the same 12 cache and boundary cases and five image-format cases. Their ordinary contest suites passed 366 tests on Mac and 355 on Linux. [Mac optics](mac-optics.json.gz) · [Linux optics](linux-optics.json.gz) · [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt)

To rebuild, run the [shared builder](../../../maze-exact-reuse/selected-notebook/build.py) on the frozen nearby-flower notebook with the [filter patch](../../../maze-exact-reuse/candidate.patch) and the parent SHA-256 from `identity.json`. The ordinary contest builder reproduced the result on both hosts. Run `python verify.py measurements --asset maze-linux-frame512-inputs.tar.xz` to re-read every original JPEG and recalculate the CPU comparison. [Original recording](https://github.com/lucronn/sdcp/releases/download/maze-linux-frame512-inputs/maze-linux-frame512-inputs.tar.xz) · [Registration before timing and live play](https://github.com/lucronn/sdcp/issues/35#issuecomment-7884071981)
