# Reading two buttons used to take a whole picture

The older experimental notebook found possible button labels in a 320-pixel-wide thumbnail, then expanded the 1,512 × 982 game picture to read them. The new decoder returns the original pixels inside three rectangles in a single pass. Two held button labels. The third held part of the heading and was discarded by the existing reader. Both players still receive the entire JPEG. [Watch the 19-second comparison](https://lucronn.github.io/sdcp/#replay-0b856c552a2fb458) · [Original organizer picture](../../ubuntu-opening.jpg) · [Implementation](regions.patch)

![Actual full-resolution pixels returned in each version](returned-pixels.png)

Across the original opening and 24 known Chromium menus, the two notebooks produced the same 51 grayscale crops and the same 25 choices on each host. This includes leaving all 12 ambiguous or absent targets alone, and finding 10 of the 12 targets on the Chromium menus that had an answer. Each new read used one native call. On the opening, full-resolution output fell from 1,484,784 RGB pixels to 10,782, a 99.27% reduction. That counts returned pixels. Both versions also generate a thumbnail, and the decoder needs scanline scratch space. [Mac cameras and individual times](mac-readings.json) · [Ubuntu cameras and individual times](ubuntu-readings.json)

| Median on the same opening | Mac, before → after | Ubuntu, before → after |
| --- | ---: | ---: |
| Prepare the full-size crops, 40 alternating pairs | 8.46 → 3.03 ms | 3.21 → 1.02 ms |
| Decide which button to choose, 8 fresh process pairs | 124.0 → 87.3 ms | 61.6 → 62.7 ms |

The registered Ubuntu crop target was a 30% reduction. The observed reduction was 68.1%. Whole-decision medians on Ubuntu were 61.6 → 62.7 ms. The button reader still checks each candidate at five visual thresholds and, when needed, at two text contrasts. The original reader handles unsupported image formats and missing native support. The notebook passed 899 installed tests. [Registered thresholds](registration.md) · [Installed tests](installed-tests.txt) · [Fallback and geometry tests](test_label_regions.py)

## The first move with the game running

Each Ubuntu pair played the same seed and menu in separate fresh organizer games on one runner. A complete game needed the next decision on frame 8, all 149 decisions, all 596 pictures and at least three verified rounds. The table shows every pair. [Timing rule recorded before the games](rematches.md) · [Recomputed organizer requests](results.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51721102053)

| Ubuntu pair | First reply, before → after | Next decision frame | Verified rounds |
| --- | ---: | ---: | ---: |
| serif | 125.7 → 112.3 ms | 12 → 8 | 6 → 6 |
| repeat-a | 123.7 → 125.3 ms | 8 → 12 | 6 → 6 |
| repeat-b | 82.6 → 80.9 ms | 8 → 8 | 6 → 6 |
| repeat-c | 127.3 → 120.6 ms | 12 → 8 | 6 → 6 |

Across the four Ubuntu pairs, median first replies were **124.7 → 116.4 ms** and complete games were **2/4 → 3/4**. Both versions made zero clicks in the separate duplicate-label game. The new player met the registered game timing threshold.

The separate Mac unique-label pair took 357.5 and 74.0 ms for the opening reply and received 596 and 596 pictures. Its confirmed rounds were 6 and 6. Both Mac players withheld every click on the duplicate. Mac matched all 149 controls and decision pictures in 3/4 stock games. Differences occurred in blarglike (144/149 turns, 80 matching moves, 45 matching pictures). Ubuntu matched all 149 controls and decision pictures in 4/4 stock games. A private Kaggle CPU save ran offline and returned the same 30 cells, with all six native helpers compiled. [Mac games](mac-games.json) · [Mac stock games](mac-stock.json) · [Ubuntu stock games](ubuntu-stock.json) · [Kaggle save](hosted.json) · [Qualification](qualification.json)

## The practice download

Two clean downloads played the same 30 seconds on the Mac. The previous practice player made 0 clicks and cleared 0 rounds. The new reader made 25 clicks and cleared 6 rounds. This compares the whole text reader with the current practice download. In the 32-episode replay, each host matched all 6,418 recorded moves in each of the two orders. The new notebook stays experimental. In the Mac stock maze it missed 5 decisions and scored 16 points against the previous download's 20. The longest reply before a missed turn took 463 ms. [Public game](public-game.json) · [Both replay orders on Mac](mac-boundaries.json) · [Ubuntu replay](ubuntu-boundaries.json) · [Mac maze clock gaps](mac-stock-clocks.json) · [Checks](qualification.json)

## Reproduce

Download the paired-view [parent source](https://github.com/lucronn/sdcp/releases/download/paired-menu-views/practice-source.tar.gz) and stage the organizer files using the [pinned kit](https://github.com/lucronn/sdcp/blob/main/benchmarks/submission-output/public-roster/hosted-linux/inputs.json). Run `python build.py PARENT_SOURCE KIT OUT` in this directory to rebuild the notebook. Run `python measure.py PARENT_PACKAGE OUT KIT readings.json` with the notebook environment and native English reader installed. For fresh games, the runner two directories up accepts `--label-regions`. Its `hosted` mode produces the Ubuntu clocks, cameras and original scorecards.

Download the five Ubuntu camera archives and `scores.tar.gz` from the [release](https://github.com/lucronn/sdcp/releases/tag/printed-menu-regions). Unpack the score archive beside the cameras, then run `PYTHONPATH=KIT python audit.py ARCHIVES KIT results.json`. To render the film extract `public-game.tar.gz` and run `PYTHONPATH=KIT python film.py output.mp4 poster.png EXTRACTED/serif`. [Release file digests](archives.json) · [Tracking issue](https://github.com/lucronn/sdcp/issues/233)
