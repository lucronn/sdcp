# Five rows across the court

The player samples five grayscale rows when it checks a paddle-shaped object for court walls. A vertical edge counts only if all five rows change brightness in the same direction by the same minimum amount. The old Python loop classified one column at a time, stored the signs, then walked them again to group adjacent columns. SDCP's native reader groups them as it reads them. The notebook still decodes the JPEG and makes its decision from the original picture. Each returned position, including a half-pixel edge, must agree with the original loop.

On the archived keyboard Breakout game, all **1,726** five-row checks returned no common edge. Checking that more cheaply brought whole-player CPU from **167 to 114 ms** on the Mac. On Pong, 713 bands contained 1,702 edge runs in total. CPU fell from **132 to 113 ms**. The replay enlarges the exact five rows for one candidate in each picture. Where several were measured, it shows a pair that fits if one exists, otherwise the lowest candidate. [Watch both games](../../../../media/practice-demos/five-rail-rows/measuring-court-walls.mp4) · [Native implementation and fallback](reader.patch) · [Each Mac sample](timing-mac.json)

## Results

All three notebooks made the same **447 decisions** on the three recorded courts. On keyboard Breakout the new notebook used **36.2% less player CPU on Mac and 39.7% less on Ubuntu** than the selected release entering the test. Pong saved **22.8% and 22.4%**. Fresh pairs matched 596 decisions and 2,384 delivered game frames (all four pairs matched).

| Recording and host | Original selection | Earlier edge reader | New reader | Saved vs. original | Saved vs. earlier |
| --- | ---: | ---: | ---: | ---: | ---: |
| Keyboard Breakout, Mac | 178.2 ms | 167.2 ms | 113.7 ms | 36.2% | 32.0% |
| Keyboard Breakout, Ubuntu | 416.4 ms | 375.3 ms | 251.3 ms | 39.7% | 33.1% |
| Keyboard Pong, Mac | 146.4 ms | 131.8 ms | 113.0 ms | 22.8% | 14.3% |
| Keyboard Pong, Ubuntu | 305.8 ms | 267.5 ms | 237.3 ms | 22.4% | 11.3% |
| Mouse Breakout, Mac | 103.4 ms | 88.2 ms | 89.7 ms | 13.2% | -1.6% |
| Mouse Breakout, Ubuntu | 224.8 ms | 167.5 ms | 204.8 ms | 8.9% | -22.3% |

Mouse Breakout made zero rail checks. In the original Ubuntu comparison the trial took 205 ms against the earlier reader’s 167 ms. A separate Ubuntu runner repeated the warmed mouse recording in isolation five times with each combination of Python and native code. The two original combinations measured 180 ms for the trial and 193 ms for the earlier build. The ordering reversed. [Isolated measurements](mouse-control.json) · [Diagnostic code](mouse_control.py) · [Independent run](https://github.com/lucronn/sdcp/actions/runs/51687075362). [Mac samples](timing-mac.json) · [Ubuntu samples](timing-ubuntu.json)

The first Mac qualification used the eight-game practice roster. I stopped it after 149 memory turns and 65 racing turns. The official four-game qualification used all 102 pinned organizer files. The Mac stock archive includes both partial turn ledgers under `excluded-attempt/`.

The regular four-game circuit matched its archived same-host selection in **all eight comparisons**. Both Ubuntu save layouts executed all 26 cells and compiled the six helpers. The private offline Kaggle save completed. I ran its returned notebook against the two fresh Mac court cameras and all 298 controls matched. The new build qualified for selection. [Mac circuit](stock-mac.json) · [Ubuntu circuit and saves](stock-ubuntu.json) · [Hosted result](kaggle.json) · [Selection checks](qualification.json)

The same compiled function in the SDCP checkout reproduced every sampled band from the games. I also tested five rows from each of 165 recorded editor fields. The installed helper matched the independent NumPy calculation on all 165. [Editor measurements](editor-bands.json) · [Editor check](editor_rows.py)

[Fresh Mac game cameras and gateway times](fresh-mac.json) · [Fresh Ubuntu game cameras and gateway times](fresh-ubuntu.json) · [Original cameras, source and notebook](https://github.com/lucronn/sdcp/releases/tag/five-rail-rows)

## Reproduce

The experiment freezes the selected notebook, the earlier edge-reader trial and the new trial. It compares all three on identical observations on Mac and Ubuntu. Whole-player thread CPU is the sum across all 149 decisions in a 30-second recording. The reported number is the median of seven complete episodes. Mouse Breakout uses a different path and supplies a control for timing variation. [Registered comparison](registration.md) · [Three frozen notebook identities](builds.json) · [Measurement harness](measure_players.py) · [Fresh games](fresh_games.py) · [Selection criteria](selection.md)

With the dependencies from the Linux workflow installed, run `python hosted_scanlines.py /tmp/sdcp-rail-study` from this directory using a new output path. This rebuilds the notebooks, checks every sampled band against the scalar implementation, times the full players and runs four fresh native games. [Linux workflow](../../../../.github/workflows/changed-court-outlines.yml) · [Stock-game and notebook-save checks](stock.py)

To verify the published outcomes, download all nine assets from this release and the preceding selection’s [stock-comparisons.tar.gz](https://github.com/lucronn/sdcp/releases/download/covered-warehouse-target/stock-comparisons.tar.gz), then run `python validate.py ASSET_DIRECTORY /path/to/stock-comparisons.tar.gz`. [Recorded hashes](archives.json) · [Public court job](https://github.com/lucronn/sdcp/actions/runs/51686307804) · [Public stock-game and save job](https://github.com/lucronn/sdcp/actions/runs/51686459929)
