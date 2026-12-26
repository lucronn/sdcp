# One Snake turn, two searches

At 5.4 seconds both Snake players wanted to turn down. My earlier player took 462 squares off its search queue. The new one started at the food and searched 17 distance layers covering 476 squares in total. [Watch the 10-second comparison](https://lucronn.github.io/sdcp/#replay-f67a20affb7a007a) · [Search code](planner.patch) · [Frame receipt](film.json)

Across two ten-minute recordings on Mac and Ubuntu, route search was **6.4–6.8× faster**. Reading the pictures and choosing the controls together used **5.7–7.7% less CPU**. Both players made the same **5,998 decisions** on the two recordings on each host. Each value below is the median of three complete replays. The isolated route measurement uses the same pictured inputs in a separate pass. The complete-player measurement times the normal decision call with JPEG decoding, perception, route finding and steering included. CPU time excludes the interval waiting for the next game picture.

| Host and recording | Route CPU for the full recording | Complete player CPU | Complete player reduction |
| --- | ---: | ---: | ---: |
| Mac, wide | 153.4 → 22.7 ms | 2.037 → 1.900 s | 6.7% |
| Mac, tall | 172.2 → 26.2 ms | 2.181 → 2.056 s | 5.7% |
| Ubuntu, wide | 380.9 → 57.4 ms | 5.605 → 5.217 s | 6.9% |
| Ubuntu, tall | 424.3 → 66.3 ms | 6.546 → 6.041 s | 7.7% |

The recorded wide game made 2,634 route calls. The tall game made 2,661. I measured each board and host against the registered limits of 2× for route search and 5% for the complete player. **4/4** comparisons reached both. [Mac timings](mac.json) · [Ubuntu timings](ubuntu.json) · [Registered comparison](registration.md)

On a new food sequence, both notebooks collected **10 apples in 30 seconds** under each keyboard layout. On ordinary arrows and on the reassigned letters, the two versions matched all **149 replies and 596 camera frames** per game. The candidate also replayed **596/596** decisions from the four stock competition games. Only the growing-trail cell in the 27-cell notebook changed, and the source passed 902 installed tests. [Fresh games and confirmed pickups](fresh.json) · [Four stock games](stock.json) · [Notebook comparison](scope.json) · [Test output](installed-tests.txt)

An earlier Ubuntu worker measured **52.3%** lower complete CPU on the tall board. The checked-import run measured **7.7%** there. On a third worker I kept one player loaded and exchanged only its route function. In the second run order, the *same new route* took **5.27 s** and then **13.12 s** for complete play. JPEG and array conversion alone went from **3.64 to 10.31 s**. Across all eight passes, the original route used **370–389 ms**, and the new route used **69–79 ms**. Each pass matched 2,999 decisions. The cause of the first worker’s 52% reading remains unresolved. [First measurements](ubuntu-first.json) · [Component timings](attribution.json) · [Diagnostic protocol](attribution.md) · [Native diagnostic](https://github.com/lucronn/sdcp/actions/runs/51897956222)

## How the turn stays the same

Each bit represents one square. The new search starts at the pictured food. One expansion finds all free squares a single step farther away. The first layer to touch any legal neighbor of the snake gives the shortest possible route. On a tie, the player keeps its previous preference for straight, clockwise, then counterclockwise. The game rules decide whether the opposite edges connect. The comparison covered all 165,888 occupied-head cases on the 3 × 3 board, plus 4,800 rectangular and narrow-board cases. [Exhaustive comparison](compare_boards.py) · [Results](boards.json)

## Reproduce the numbers

Download the assets from the experimental release into one directory. From this study, run `python verify.py PATH_TO_ASSETS` in the practice Python environment. It reconstructs medians from per-decision nanosecond samples and scores the four live games from the original pictures. To rebuild and repeat the CPU measurement on a fresh Linux worker, run `python hosted.py EMPTY_DIRECTORY`. The first local timing launch picked up an archival module before any sample. The measured runs explicitly check the installed module paths. [Download notebook, source and raw games](https://github.com/lucronn/sdcp/releases/tag/snake-route-layers) · [Native benchmark](https://github.com/lucronn/sdcp/actions/runs/51897648471) · [Issue 247](https://github.com/lucronn/sdcp/issues/247)
