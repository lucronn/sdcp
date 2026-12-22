# Reading the whole board on a narrow screen

On the original Minesweeper game's 375-pixel layout, the released notebook read only the upper-left 25 squares. All 100 were visible. It opened 11 safe squares in a minute. The candidate locates all 100 centers on the same opening. Its largest error against the independently measured centers is half a pixel. [Released player's original bitmap and measurements](calibration/) · [Registered native game](https://github.com/lucronn/sdcp/issues/140)

![The two sets of detected centers on identical original game cameras](calibration/centers.png)

## The first phone-width game

The original player opened 11 of 80 safe squares. The grid-only repair opened all 80 and stopped with one flag. The next build read both visible bevels of the flag button at the left edge of the camera. It marked the remaining mines and the game displayed **YOU WIN! at 51.7 seconds**. All three players received all 299 decisions and the same opening JPEG. [Original win picture](calibration/win.jpg) · [First repair's last board](calibration/grid-only-finish.jpg) · [Full winning game on native Linux](https://github.com/lucronn/sdcp/actions/runs/51129692235)

The fixed-size heading checker initially reported an unrecognized print at 51.7 seconds. The original narrow-screen JPEG visibly reads “YOU WIN!”. It is now a separate transcribed reference for the external checker. [Heading witness and digest](calibration/heading-witness.json)

The board alternates between 35- and 36-pixel cell widths. The released reader extrapolated from the first two boundaries. After five cells, it expected the next edge in the wrong place. The candidate updates its spacing estimate as it sees more edges. It also checks contrast across three pixels when resizing spreads one edge over several pixels. On archived pictures scaled to 75% and 125%, it recovered both missing outside columns and stayed within half a pixel of the reference centers. [Archived image checks](archive-geometry.json) · [Change to the reader](reader.patch)

The external measurement follows the connected dark bevel of each covered square in the original JPEG. It requires ten rows of ten complete square bevels before reporting a reference grid. The player reads the image independently. The referee follows each click through the organizer acknowledgment and looks for the resulting tile change in the delivered pictures. [Picture checker](referee.py) · [Cell-center comparison](geometry.py)

## Three matched screen sizes

Each pair started on the same JPEG and seed, played for 60 game seconds and delivered all 299 decisions and 1,200 drawn frames. The 900-pixel control repeats the 375-pixel seed. The 413-pixel game uses a fresh seed and the candidate ran first. The second notebook was frozen before opening either comparison.

| Browser width | Previous notebook | Frozen candidate |
| --- | --- | --- |
| 375 px | 11 safe squares, unfinished | 80 safe squares, 20 flags, won at 51.7 s |
| 413 px | 32 safe squares, unfinished | 80 safe squares at 26.5 s, hit a mine at 27.1 s |
| 900 px | Won at 51.7 s | Won at 51.7 s, all 299 controls and decision pictures matched |

The candidate located all 100 centers within half a pixel on both narrow boards. Every click was acknowledged. The 413-pixel game exposed the entire field on a loss, so the checker stops counting safe squares immediately before the game-over picture. The original edge classifier measured 100 exposed faces on that picture, including 20 mines. The referee now retains that raw count alongside the 80 squares opened during play. The organizer returned no numeric practice score for this game. [Six game measurements](results.json) · [18-second side-by-side](playing-the-full-grid.mp4) · [Fresh board on Linux](https://github.com/lucronn/sdcp/actions/runs/51130373859) · [Original-size control](https://github.com/lucronn/sdcp/actions/runs/51130380845)

### The last click on the fresh board

Look at the rightmost two clues in the second row from the bottom. Both read **2**. The notebook read both correctly. Its deduction marked 19 covered squares as mines and picked the bottom-right square as safe. The next picture says **BOOM! Game Over!** and shows three mines touching each of those clues. The footer still showed 20 flags left before the click. This gives a concrete follow-up for the player. Check whether the visible flag count and covered squares agree with a proposed reveal. [Before the click](calibration/last-playable.jpg) · [Actual loss screen](calibration/loss.jpg) · [What the frozen reader saw](calibration/last-decision.json) · [Transcribed loss heading](calibration/loss-witness.json)

## Released notebook and reproduction

The selected notebook passed 605 source tests with its six native helpers built, both Kaggle save layouts and all four 30-second stock games. Its predecessor passed 600 source tests. All 596 stock controls and their decision pictures matched. A first local test command ran before the helper build and was stopped. The prepared package and the installed source each passed the full suite with no skips. The full-length stock rehearsal in issue 94 is a separate run of the preceding notebook. [Short stock checks and saves](compatibility.json) · [Selection receipt](selection.json) · [Release files and hashes](release-assets.json) · [Linux qualification](https://github.com/lucronn/sdcp/actions/runs/51129715727)

Download the four assets from the [release](https://github.com/lucronn/sdcp/releases/tag/responsive-minefield). The camera archive includes all six final games and the grid-only calibration attempt. Extract the matching parent and candidate source archives into separate directories. From this repository, with Pillow and NumPy installed and FFmpeg available, run the following commands. The camera report and the stock report should match the two checked-in JSON files.

```sh
study=benchmarks/pictured-minefield/responsive-grid
mkdir -p originals stock candidate parent
tar -xf responsive-cameras.tar.zst -C originals
tar -xf stock-and-saves.tar.zst -C stock
tar -xzf practice-source.tar.gz -C candidate
gh release download pictured-second-player --repo lucronn/sdcp -p practice-source.tar.gz -D parent
tar -xzf parent/practice-source.tar.gz -C parent
python candidate/build_submission.py rebuilt.ipynb
cmp rebuilt.ipynb sdcp-contest.ipynb
python "$study/compare.py" originals/cameras parent/minefield.py candidate/minefield.py
python benchmarks/three-in-a-row/check_compatibility.py stock --study "$study" --source-tests 600 605
python "$study/film.py" originals/cameras "$study/chapters.json" comparison.mp4
```

The next test will check whether the visible flag count can prevent the last click on the fresh board. [Follow the endgame experiment](https://github.com/lucronn/sdcp/issues/141)
