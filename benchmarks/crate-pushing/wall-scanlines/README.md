# Measuring the walls after a crate moves

Each time the player pushed a crate, it measured the warehouse walls again. Its grid finder only looked at every fourth row and column, but it classified wall colors across the whole image first. I changed it to classify those rows and columns directly. When the wall readings still match byte for byte, the player can reuse the coordinates. It always reads the player, crates and goals from the current picture. Both builds receive a full JPEG from the organizer. [Changes to the reader](reader.patch) · [Watch the original picture and the samples it used](https://lucronn.github.io/sdcp/#replay-558e628a60ebd59d)

## CPU time on the same recording

The player finished the original four-crate board at 5.0 seconds on the game clock. I replayed all 149 callbacks in seven alternating pairs of fresh processes on each host. Each pair received the same camera and controls for that host. The table gives the median total CPU inside `Agent.step`, including image decoding, recognition, and the move search. The first 25 callbacks cover the final push and its pictured result. [Registered protocol](registration.md) · [Mac timings](timing-mac.json) · [Ubuntu timings](timing-ubuntu.json)

| Host | Through the win, old → new | Less CPU | Full 30 s, old → new | Less CPU | First callback | Grid-axis measurements |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac | 57.4 → 32.5 ms | 43.3% | 58.2 → 33.4 ms | 42.6% | 12.9 → 12.6 ms | 50 → 9 |
| Ubuntu | 161.5 → 95.5 ms | 40.8% | 164.0 → 98.0 ms | 40.2% | 39.7 → 38.1 ms | 50 → 13 |

On each recording the readers agreed on the grid, player, crates and goals across 596 frames, and both notebooks returned all 149 original controls. They also agreed on ten earlier board openings and on a shifted, reframed, stretched, obscured, blank and restored board. Changing the viewport forces the reader to measure both axes again. An invalid grid withholds a move. [Replay and controls](replay.py) · [Native helper tests](test_wall_scanlines.py) · [849 installed tests](installed-tests.txt)

## Fresh games

I froze both notebooks before opening Boxoban layouts 13 and 14. Each played both four-crate boards on Mac and native Ubuntu in anonymous 30-second organizer sessions. Board 13 used a 1050 × 880 viewport. Board 14 used 1190 × 920, and the trial went first. The practice fixture uses Tania Rascia’s Sokoban with its previously published goal-count correction. The notebook receives the game camera and written controls. The separate scorer checks the accepted final arrow, the crate in front of its empty goal, the win screen and its next frame. The organizer’s numeric score for this fixture is zero. [Frozen notebooks](builds.json) · [Practice fixture](../goal-check/) · [Native Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51675770356)

| Host, board | Pictured win | CPU through win, old → new | Changed-picture reply, median | Opening reply |
| --- | ---: | ---: | ---: | ---: |
| Mac, 13 | 6.6 s | 151.0 → 116.0 ms | 4.58 → 3.48 ms | 69.7 → 81.5 ms |
| Mac, 14 | 4.4 s | 128.7 → 95.4 ms | 5.30 → 2.81 ms | 65.1 → 76.7 ms |
| Ubuntu, 13 | 6.8 → 6.6 s | — → 187.0 ms | — → 5.23 ms | 140.8 → 118.9 ms |
| Ubuntu, 14 | 4.4 s | 245.3 → 167.1 ms | 9.44 → 5.45 ms | 118.0 → 120.4 ms |

Three pairs matched on all 149 controls and 596 consecutive frames. On Ubuntu board 13 the earlier player missed the second turn and camera frames 5–8. Across common frame numbers, 129 of 148 controls and 465 of 592 images matched. Both board readers returned identical boards on each available timeline. The new player completed the clock and won at 6.6 s. The earlier player's final push, win screen and next picture match the independently scored photos four frames later, at 6.8 s. The gap prevents a full-clock comparison. All eight raw recordings are included. [Mac games](mac-games.json) · [Ubuntu games and missing-frame receipt](ubuntu-games.json)

Each live table entry comes from one game per notebook. The changed-picture column measures the relay round trip after the opening and through the winning frame. The revised player's opening took longer in each of the three complete pairs. The preregistered CPU target passed on both hosts. The requirement for a clean clock and matching controls in every fresh pair failed on Ubuntu board 13. The notebook remains experimental. [Registered thresholds](registration.md)

I also replayed eight earlier Mac episodes in order through one persistent player. Both notebooks produced the same 1,192 controls. The camera archive records the held keys and omits the pending input program. Both replays differed from the original live race on the same 34 of its 149 replies. The other seven episodes matched the original controls. The selected practice notebook remains the earlier qualifying build. [Roster replay](roster.json) · [Selected notebook](../../four-color-memory/one-new-light/selection/)

## Reproduce

Download `board-zero.tar.gz`, `mac-fresh.tar.gz` and `ubuntu-fresh.tar.gz` from the release. Use the pinned Python requirements, `tesserocr==2.13.0`, a C compiler, and libjpeg development headers. Put the English fast Tesseract model in a directory as `eng.traineddata`. The scorer verifies its digest when the win screen needs OCR. From this directory, run the command below. It rebuilds both released notebooks, compiles their six native helpers, checks archive bytes, re-scores the fresh game pictures and recalculates both published timing medians. [Release and cameras](https://github.com/lucronn/sdcp/releases/tag/warehouse-wall-scanlines) · [Archive checksums](archives.json) · [Python requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [English model](https://github.com/tesseract-ocr/tessdata_fast/blob/main/eng.traineddata)

```sh
python verify.py PATH_TO_CAMERA_ARCHIVES PATH_TO_MODEL_DIRECTORY
```

To gather new timings and play fresh games on a native Ubuntu runner, use the workflow. Its replay command is also available locally as `python replay.py compare PREVIOUS_SOURCE TRIAL_SOURCE KIT HOST_BOARD_ZERO OUTPUT_JSON mac` or `ubuntu`. The native helpers must be built for the machine running that command. [Ubuntu workflow](../../../.github/workflows/warehouse-wall-scanlines.yml) · [Tracked comparison](https://github.com/lucronn/sdcp/issues/216)
