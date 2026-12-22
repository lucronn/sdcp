# The same motion estimates with less CPU

The player estimates how fast a log or car moved by sliding two strips of pixels past each other. The earlier version allocated new arrays at every offset. The revision packs each strip and its visible area into bits once, then counts the visible differences at each offset. It keeps the same score, tie order and threshold for declining a reading. [Watch the motion reading beside the actual game](river-motion.mp4#t=2.5)

| Original 90-second camera | Earlier decision CPU | Revised decision CPU | Reduction | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| May | 4.96 s | 3.69 s | **25.7%** | 19.3 → 15.5 ms |
| July | 4.29 s | 2.89 s | **32.6%** | 15.4 → 10.3 ms |
| August | 3.86 s | 3.16 s | **18.1%** | 15.6 → 14.1 ms |

These are full participant decisions on an Apple M4. Each game used five alternating fresh-process pairs. The organizer was also playing a separate practice game. All **9,045** motion calls returned exactly the same signed shift, and both players returned all **1,346 original controls**. These particular recordings contained no unknown shift. The tests exercise missing and occluded pixels, tied matches and the exact 16% mismatch boundary. [All 30 timing runs](timing.json) · [Shift counts and controls](shifts.json) · [Conditions published before timing](registration.md)

The patch rebuilt notebook `2f59d87f` exactly against the five-bay source. All 647 installed tests passed. The notebook also reproduced 2,093 moves on seven Linux Minesweeper recordings. [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/packed-motion-1.ipynb) · [Source patch and tests](reader.patch) · [Notebook digests](builds.json) · [Earlier board receipts](previous-boards.json)

To reproduce the measurements, extract the three original game archives into one directory. Apply the patch to a copy of the five-bay source with `patch -p1 -i /path/to/reader.patch`. Run `python compare_motion.py earlier-source revised-source kit originals`, then `python timing.py earlier-source kit originals --candidate revised-source`. The Ubuntu qualification repeats these three colored-camera measurements alongside the two monochrome games and stock checks. [May originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/combined-steering-may.tar.zst) · [July originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/onward-july.tar.zst) · [August originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/onward-august.tar.zst)

On native Ubuntu, whole-decision CPU fell **25.3% on May, 28.4% on July and 28.0% on August**. The median 95th-percentile decision fell from 15.0 to 11.3 ms, 14.6 to 11.8 ms and 16.0 to 12.7 ms respectively. The 1,346 moves and 9,045 shifts reproduced across both machines. [Ubuntu timing samples](ubuntu-timing.json) · [Recomputed comparison](ubuntu-motion.json) · [Ubuntu shift receipts](ubuntu-shifts.json)

## The faster river reader is the selected release

The new notebook is available after all four Ubuntu jobs passed. It returned the same **1,346 moves** on three river recordings with **25.3–28.4% less decision CPU**. The two native crossing pairs each preserved all 149 decisions and 596 pictures. All 596 stock-game decisions and pictures matched. Both save layouts passed, the released source rebuilt the notebook exactly, and all 647 tests passed. [Download the release](https://github.com/lucronn/sdcp/releases/tag/packed-lane-motion) · [Native scorecards](native-results.json) · [Selection receipt](selection.json)
