# One different step in the maze

At 94.2 seconds the selected contest player was about to return to an empty square it had just left. The trial took a step toward the stairs. It reached the next floor 10.6 seconds sooner with six more units of charge and two fewer nutrients. By 200 seconds the selected notebook had reached **972 points**. The trial had reached **1,026**. Both peaks came on floor 27. [Mac scorecard](mac-diagnostic.json) · [First games and release criteria](registration.md)

The maze player reads the board and counters from the organizer’s decision pictures. The trial remembers four landings. It checks that each move was accepted and cost one charge, that the player alternated between the same two squares, and that nothing was collected. It can then take one affordable step toward visible stairs. A flower or battery next to the player keeps its normal priority. [Navigator change](walk.patch) · [Regression cases](test_charged_walk.py)

The Mac games shared their first 472 pictures. On picture 471 one player chose up and the other chose down. The different landings appeared 0.4 seconds later. The trial intervened twice on floor 14. All 999 decisions from each notebook replayed, and every subsequent observation acknowledged the preceding action. The selected game is the original 200-second run from the previous milestone. [Original selected release](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square) · [Trial notebook and new Mac camera](https://github.com/lucronn/sdcp/releases/tag/maze-repeated-walk-trial)


## The first five comparisons

| Host and board | Peak by 200 s | Peak by 240 s | Alternate steps | Pictured landings |
| --- | ---: | ---: | ---: | ---: |
| [Mac · Nov 18](mac-diagnostic.json) | 972 → 1,026 | — | 2 | 2 |
| [Ubuntu · Nov 18](ubuntu-diagnostic.json) | 936 → 1,026 | 1,320 → 1,302 | 2 | 2 |
| [Ubuntu · Nov 13](ubuntu-control.json) | 1,000 → 1,092 | 1,392 → 1,519 | 2 | 2 |
| [Ubuntu · Nov 19](ubuntu-nov19.json) | 1,248 → 1,344 | 1,824 → 1,888 | 2 | 2 |
| [Ubuntu · Nov 20](ubuntu-nov20.json) | 32 → 32 | 32 → 32 | 0 | 0 |

Every row compares the selected notebook with the trial on its first registered clock. The Mac clock ended at 200 seconds. The Ubuntu 200-second reading came with 40 seconds left to play. Both notebooks receive the remaining time. Scores come from the original game counters. Each player received 999 decisions on Mac and 1,199 per Ubuntu game. The independent audit replayed every decision and checked each following input receipt. [Registered criteria](registration.md) · [Per-board gates](results.json) · [Accepted arrows and pictured landings](landings.json) · [Runner and package identities](native-runs.json)

The new rule added **10.0 ms of decision CPU across 470 turns** (0.8%) on the Mac before the players diverged. Both saw the same pictures and receipts. I reversed the order across four timing rounds. [All four rounds](mac-timing.json) · [Timing command](timing.py)

On November 13 the first diversion reached the next floor 2.2 seconds sooner. The selected player carried 22 nutrients there and the trial carried 22. On November 18 the trial left that floor two nutrients behind. [Control arrows and landings](ubuntu-control.json) · [November 18 arrows and landings](ubuntu-diagnostic.json)

The four-minute peak fell from **1,320 to 1,302** on November 18. The trial reached floor 31 with 42 nutrients. The selected player reached floor 30 with 44. I kept the one-square notebook as the contest download. [Selection](selection.json)

## Reproduce a comparison

The ordinary restore command selects the verified compact camera download for the measured pairs. Add `--index` with this study’s `archives.json` to choose the original full-file release. [Camera sizes and restore checks](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/paired/)

Use Python 3.12, the organizer dependencies, GitHub CLI, Zstandard, a C compiler and libjpeg. From the publishing checkout run the following commands. The first command installs the host Python dependencies. The second downloads the two registered releases and their organizer kit, checks the archive digests and reproduces both notebooks' moves from their recorded JPEGs. It compares the original pictured counters, landings and receipts with the published scorecard.

```sh
python3 -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python3 benchmarks/maze-reserves/repeated-walk/restore.py mac diagnostic /tmp/walk-assets /tmp/walk-mac
```

The Mac pair reuses the 98.6 MB selected camera from its original release. The new archive contains the trial camera and both practice records. [Asset names, sizes and digests](archives.json)

Use `ubuntu diagnostic`, `ubuntu control`, `ubuntu nov19` or `ubuntu nov20` with a fresh work directory for each longer pair. Run `python3 benchmarks/maze-reserves/repeated-walk/qualify.py` to check the five published scorecards. To regenerate the video from a restored Mac pair, run the following from this benchmark directory.

```sh
python3 film.py /tmp/walk-mac results.json /tmp/one-different-step.mp4
```

[Side-by-side replay](https://lucronn.github.io/sdcp/#replay-40feb237e8da7b7e) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51947864094) · [Mac cameras replayed on a clean Linux host](https://github.com/lucronn/sdcp/actions/runs/51948622690) · [Issue 265](https://github.com/lucronn/sdcp/issues/265)
