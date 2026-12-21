# Reading the numbers on two new Linux puzzles

The first portable notebook solved **0 of 2** fresh sliding puzzles on Linux. After I added the digits from the font the game actually drew, the revised notebook solved **2 of 2**. The 3×3 finished at 4.8 game seconds with 21 confirmed moves, and the 4×4 finished at 12.2 game seconds with 58 confirmed moves. I selected the updated practice notebook.

[Watch the 3×3](same-3x3.mp4) · [Watch the 4×4](same-4x4.mp4) · [First two failed shuffles](../#two-fresh-puzzles)

| Frozen notebook | Board | Seed | Solved | Turns | Confirmed moves | Game seconds |
|---|---:|---:|---|---:|---:|---:|
| First portable | 3×3 | 623017 | No | 350 | 0 | 70.4 |
| Browser digits | 3×3 | 623017 | Yes | 22 | 21 | 4.8 |
| Browser digits | 4×4 | 481279 | Yes | 59 | 58 | 12.2 |
| First portable | 4×4 | 481279 | No | 350 | 0 | 70.4 |

I used the same opening and five decisions per game second for both notebooks. When one finishes first, its last picture stays on screen with the time it finished. The organizer supplied each game picture and applied the requested move. A separate reader checked it against the next picture.

On the two earlier openings, showing the first notebook just Liberation Sans Regular restored both complete readings. The new reference adds 10,715 bytes over that trial and 32,525 over the release installed when the study began. The source archive rebuilds the frozen notebook. The first attempt to subset the typeface missed the spacing of 11. Its Linux check stopped before either fresh board opened. The corrected subset retained kerning. All 90 comparisons with the full font matched on Debian. Both candidates read all 32 archived boards in both Linux font profiles and their full 492-test suites passed on both.

[Registered criteria](registration.md) · [Original Debian evidence](debian-originals.tar.gz) · [Results and selection](results.json) · [Original font diagnosis](liberation-opening-profiles.json) · [First failed preflight](preflight/worker.log) · [Font license](fonts/copyright) · [Source build](practice-source.tar.gz) · [Experiment](https://github.com/lucronn/sdcp/issues/92)

[Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/browser-digit-reference/sdcp-contest.ipynb) · [81 replies from the downloadable file](delivery/)
