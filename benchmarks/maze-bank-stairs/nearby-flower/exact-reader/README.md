# The same 128 moves with less CPU

The installed player won both independent ten-minute boards. It scored **3,692 to 744** in November and **9,828 to 9,744** in June. The filtered candidate remains a measured experiment. [Score curves, four original games and release decision](independent/)

I gave two builds of the maze player the same Linux recording. Both returned all 128 original moves. With the exact board filter, choosing those moves used **28% less CPU on Mac** and **38% less on Linux**. The new reader checks which source pixels changed and repeats the resize only for the affected parts of the board. [Filter implementation](../../../maze-exact-reuse/maze_filter.c) · [Frozen notebooks and changed source hashes](identity.json)

[![Replay of the maze player resizing 471 of 14,400 strips on frame 512](frame-512.jpg)](https://github.com/lucronn/sdcp/releases/download/maze-reader-replay/maze-reader.mp4)

The **26-second replay** follows the original decisions at game speed. The left panel shows the full normalized board. Orange on the right marks output strips whose contributing source pixels changed. On the previously late move, the filter resized **471 of 14,400 strips**. Every new scene still starts from its actual JPEG. [Download the MP4](https://github.com/lucronn/sdcp/releases/download/maze-reader-replay/maze-reader.mp4) · [Actual filter calls](filter-calls.json) · [Strip counts by frame](frame-work.json) · [Video checksum](movie-file.json)

![Seven pairs of measurements for the original and revised readers on Mac and Linux](callback-cpu.png)

Each line is a pair of fresh processes. The percentage is the median of seven paired reductions. The revised player used less CPU in six of seven Mac pairs and all seven Linux pairs. Linux used a median of 1,464 ms with the original reader and 907 ms with the new reader. On the move that had been late in live play, CPU fell from 13.1 to 8.5 ms in replay. [Checked timings](measurements.json) · [Mac pairs](mac-pairs.json.gz) · [Linux pairs](linux-pairs.json.gz)

Every byte of each 720 × 480 RGB board matched an independent Pillow resize, including the full board sent to the tile reader. The two notebooks also matched on tile levels, cells and displayed counters. Both hosts passed the same 12 cache and boundary cases and five image-format cases. Their ordinary contest suites passed 366 tests on Mac and 355 on Linux. [Mac optics](mac-optics.json.gz) · [Linux optics](linux-optics.json.gz) · [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt)

## Ten minutes of live April practice

Both readers reached floor 86 at **9:59.4**, scored **10,320** on the game screen and matched every picture and move across **2,999 turns**. On the 2,380 matched turns with a different picture from the one before, median round-trip time fell from **9.33 to 7.76 ms**, and the 95th percentile fell from **16.68 to 13.92 ms**. On the 618 exact repeats it rose from **2.18 to 2.40 ms** at the median and **4.19 to 5.36 ms** at the 95th percentile. The first turn has no preceding picture. These timings cover separate complete games on the Mac. [Original game archive](mac/april.tar.xz) · [Checked results](april.json) · [Registration](https://github.com/lucronn/sdcp/issues/33#issuecomment-7884130339)

## Four games on each host, with and without profiling

The filtered notebook delivered **2,384 of 2,384** scheduled decisions. Both hosts passed all four pictured outcomes in both modes. On Linux the previously late right arrow on frame 512 returned in **61.7 ms** with profiling, down from **184.2 ms**, and frame 516 arrived. In the ordinary circuit that same arrow took **131.6 ms**, up from **64.5 ms**. The next turn arrived in both ordinary runs. The measured CPU savings and these live round trips describe different clocks. [Original Mac games](mac/) · [Original Linux games](linux/) · [Outcome and receipt checks](circuits.json)

The installed contestant still selects `f19c42c1`. The filtered contestant now qualifies to play two previously untried layouts under the [November and June protocol](independent/protocol.md).

## Reproduce the checks

To rebuild, run the [shared builder](../../../maze-exact-reuse/selected-notebook/build.py) on the frozen nearby-flower notebook with the [filter patch](../../../maze-exact-reuse/candidate.patch) and the parent SHA-256 from `identity.json`. The ordinary contest builder reproduced the result on both hosts. Run `python verify.py measurements --asset maze-linux-frame512-inputs.tar.xz` to re-read every original JPEG and recalculate the CPU comparison. [Original recording](https://github.com/lucronn/sdcp/releases/download/maze-linux-frame512-inputs/maze-linux-frame512-inputs.tar.xz) · [Registration before timing and live play](https://github.com/lucronn/sdcp/issues/35#issuecomment-7884071981)

To reproduce the orange overlay, run `python verify.py video --asset maze-linux-frame512-inputs.tar.xz`. To render the whole replay, run `python movie.py maze-linux-frame512-inputs.tar.xz replay.mp4` with Pillow and FFmpeg installed. The renderer uses each recorded decision's original picture and the preceding source frame retained by the native filter. [Recalculated strip totals](video.json) · [Matching Mac and Linux builds](builds.json)
