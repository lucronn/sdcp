# One sideways tick before the descent

On Off Line road 259721, the car descended beside the same orange obstacle before each crash. The car and obstacle both moved six pixels per tick. In the original camera at 37.40 seconds, previously queued keys put the car’s left edge one pixel inside the orange component’s horizontal bounds. Four more down ticks kept it there. The trial substitutes one right tick and leaves the next three down ticks alone. It applies the same test to either side of the car using only the current camera, measured scrolling and accepted keys. [Driver change](planner.patch) · [Original two-crash comparison](../sideways-before-crash/)

## One sideways tick took the racer from two crashes to none

At 37.40 seconds the car was moving down beside an orange obstacle. Both were moving six pixels per tick. I let the car step sideways once. It stayed on the road for the full two minutes and scored **680**. The previous driver crashed twice and peaked at **250**.

I tested both notebooks on eight new roads. On one, the same rule turned **393 points and one crash** into **655 points and a clean finish**. The other seven tied, with every steering decision and camera frame identical. Across the eight roads the best scores added up to **4,687 and 4,949**. Crashes fell from **three to two**.

The original first life on the target road ended at 37.90 seconds with 209 points. On fresh road 583148 the first changed decision came at 15.00 seconds. The original first life ended at 48.20 seconds with 263 points. The trial finished both roads on its first life. All eleven eligible pairs delivered 599 replies and 2,396 pictures per notebook. The first trial on 690357 missed one decision. Its complete paired repeat is used here, and both originals are available.

The two other familiar roads tied at 313 and 661 points. On the 661-point clean road, three steering replies and eight camera frames changed. The cars rejoined at the next frame and the score area matched in all 2,396 pictures. On all six previously clean **new** roads, every camera and reply matched.

I selected the outward-turn notebook as the new contest download. In the four public Mac openings it matched all 596 replies and decision pictures. On Ubuntu the three other public games matched all 447 replies and 1,788 pictures, and the notebook wrote the expected result in both save layouts. It also reproduced 746 archived moves across those games and Hextris. The packaged source passed 756 tests. The working project rebuilt the same notebook bytes and passed 758 tests. Points are read from the practice game screen.

[Watch the 43-second side-by-side](descent.mp4) · [Measured decisions and scores](results.json) · [Printed scorecards](scorecards.png) · [Stock games and saves](stock.json) · [Release checks](qualification.json) · [Working build](workspace.json) · [Original games and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent)

### Previously seen roads

| Road | Previous best | New best | Previous crashes | New crashes |
| --- | ---: | ---: | ---: | ---: |
| 259721 | 250 | 680 | 2 | 0 |
| 606925 | 313 | 313 | 2 | 2 |
| 773938 | 661 | 661 | 0 | 0 |

### New roads

| Road | Previous best | New best | Previous crashes | New crashes |
| --- | ---: | ---: | ---: | ---: |
| 160215 | 677 | 677 | 0 | 0 |
| 563074 | 241 | 241 | 2 | 2 |
| 807361 | 675 | 675 | 0 | 0 |
| 755936 | 690 | 690 | 0 | 0 |
| 583148 | 393 | 655 | 1 | 0 |
| 690357 | 662 | 662 | 0 | 0 |
| 636278 | 663 | 663 | 0 | 0 |
| 928225 | 686 | 686 | 0 | 0 |

## Registered comparison

The selected release is `racing-retry-fresh-roads`. On its sixteen archived roads the trial would change **six of 9,584 replies**, on three roads. The first change on 259721 is the original decision at frame 748. The other two roads are 606925 and 773938. Give each frozen notebook two minutes on those three roads and eight new ones. The eight are the first distinct six-digit draws from Python Random seeded with 202612232109 absent from the earlier registered course lists. Alternate the first driver. Retain any incomplete pair and allow one repeat. [Replayed decisions](earlier-roads.json) · [Road schedule](courses.json) · [Frozen notebooks](builds.json)

Count a first-life recovery on 259721 only if the life lasts longer and scores above 209. On the eight new roads require at least one actual changed reply and an improved best life or crash count on a changed road, with total points held and no increase in total crashes. Report every road, including any losses. A release review also requires preserved behavior on clean courses, notebook compatibility and the normal organizer handoff. A saved restart or a result on the three previously seen roads does not establish an independent gain. [Experiment record](https://github.com/lucronn/sdcp/issues/170)

## Reproduce the races

From this directory, download the evidence into an empty directory. Use Python 3.12+, Pillow, NumPy, Polars, zstd a C compiler and the public organizer kit. The results script checks the notebook and source identities, rebuilds both notebooks and their native helpers, restores the compressed games, replays each participant against its original controls and camera bytes, and verifies the published score sheets and stock-game opening counts.

```sh
gh release download racing-before-the-descent -R lucronn/sdcp --dir /tmp/descent-assets
python descent_results.py /tmp/descent-rebuilt /path/to/organizer-kit --restore /tmp/descent-assets
```
