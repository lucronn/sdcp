# Snake reads 28 rows

My Snake player used to build an 800 × 600 RGB image to check 625 squares and four points on the border. Now it locates the board once and asks the JPEG decoder for 28 rows on each changed picture. The RGB data returned to the reader fell from **1.44 MB to 67.2 kB** on the wide board. The organizer still sends the same JPEG. [Watch the 10-second recording](https://lucronn.github.io/sdcp/#replay-03cf12c1847eee96) · [Frame receipt](film.json)

Across two ten-minute recordings on Mac and Ubuntu, the complete player used **38.0–50.5% less decision CPU** and matched all **5,998 decisions** on each host. Every one of the **3,772,742 sampled colors** matched the previous full reader on each host. The 600 × 800 tall board also used 28 rows. Its RGB output fell from 1.44 MB to 50.4 kB. The footage shows the actual returned rows in their original positions. The row lines are tinted and the center samples enlarged for visibility.

| Host | Camera | Full reader CPU | Selected rows CPU | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Mac | 800 × 600 | 1.913 s | 1.186 s | 38.0% |
| Mac | 600 × 800 | 2.041 s | 1.175 s | 42.4% |
| Ubuntu | 800 × 600 | 6.916 s | 4.133 s | 40.2% |
| Ubuntu | 600 × 800 | 7.330 s | 3.630 s | 50.5% |

The table gives the median of three alternating runs per notebook, per board and per host. Times are totals for all 2,999 decisions in a ten-minute recording. They include picture decoding, color grouping, planning and choosing the control. Each board produced 11,996 delivered camera frames. There were 8,996 consecutive repeats and 3,000 changed-picture reads. The first located the grid. The other 2,999 used the partial reader. **4/4** comparisons reached the registered 20% CPU target and 90% minimum partial-read coverage. [Mac samples](mac.json) · [Ubuntu samples](ubuntu.json) · [Frozen comparison](registration.md)

## When the board moves

The partial check uses this frame's current border and its actual JPEG dimensions. On a change the older reader locates the board again during the same turn. On both hosts the revision matched the whole-image reference after a dimension change, after shifting the board 43 pixels right and 27 down at the same size, on PNG and 4:4:4 JPEG, and with the native decoder disabled. A second food-colored square cleared the cached body and head. [Nine Mac cases](mac-boundaries.json) · [Nine Ubuntu cases](ubuntu-boundaries.json)

On a new food sequence, both notebooks collected **7 apples in 30 seconds** under each of two keyboard layouts. All **149 decisions and 596 camera frames** matched within each pair. The released source passed **906 installed tests**. The notebook's Snake and JPEG-row Python cells changed. Its four stock-game replays matched all **596 decisions** from the public practice download. [Fresh game cameras, inputs and food](fresh.json) · [Stock game controls](stock.json) · [Test output](installed-tests.txt) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/snake-selected-camera-rows)

## Reproduce the check

Download the release assets into one directory and run `python verify.py PATH_TO_ASSETS` from this study using the practice Python environment. The verifier recovers the old reader's actual coordinates, reads each RGB value from the original pictures, checks both hosts' partial-reading ledgers, and recalculates CPU medians and fresh game outcomes. For a new native timing run, use `python camera.py hosted EMPTY_DIRECTORY`. [Full reader’s original map](full-reader.json) · [Implementation](planner.patch) · [Raw file checksums](archives.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51899293382) · [Issue 248](https://github.com/lucronn/sdcp/issues/248)
