# One different step in the maze

At 94.2 seconds the selected contest player was about to return to an empty square it had just left. The trial took a step toward the stairs. It reached the next floor 10.6 seconds sooner with six more units of charge and two fewer nutrients. By 200 seconds the selected notebook had reached **972 points**. The trial had reached **1,026**. Both peaks came on floor 27. [Mac scorecard](mac-diagnostic.json) · [First games and release criteria](registration.md)

The maze player reads the board and counters from the organizer’s decision pictures. The trial remembers four landings. It checks that each move was accepted and cost one charge, that the player alternated between the same two squares, and that nothing was collected. It can then take one affordable step toward visible stairs. A flower or battery next to the player keeps its normal priority. [Navigator change](walk.patch) · [Regression cases](test_charged_walk.py)

The Mac games shared their first 472 pictures. On picture 471 one player chose up and the other chose down. The different landings appeared 0.4 seconds later. The trial intervened twice on floor 14. All 999 decisions from each notebook replayed, and every subsequent observation acknowledged the preceding action. The selected game is the original 200-second run from the previous milestone. [Original selected release](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square) · [Trial notebook and new Mac camera](https://github.com/lucronn/sdcp/releases/tag/maze-repeated-walk-trial)

## Reproduce the Mac comparison

Use Python 3.12, the organizer dependencies, GitHub CLI, Zstandard, a C compiler and libjpeg. From the publishing checkout run the following commands. The first command installs the host Python dependencies. The second downloads the two registered releases and their organizer kit, checks the archive digests and reproduces both notebooks' moves from their recorded JPEGs. It compares the original pictured counters, landings and receipts with the published scorecard.

```sh
python3 -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python3 benchmarks/maze-reserves/repeated-walk/restore.py mac diagnostic /tmp/walk-assets /tmp/walk-mac
```

The Mac pair reuses the 98.6 MB selected camera from its original release. The new archive contains the trial camera and both practice records. [Asset names, sizes and digests](archives.json)

Four paired 240-second Ubuntu games are running on the diagnostic board, the earlier November 13 control and the two previously unopened boards. The selected public notebook remains the one-square release while these comparisons run. [Native comparisons](https://github.com/lucronn/sdcp/actions/runs/51947864094) · [Issue 265](https://github.com/lucronn/sdcp/issues/265)
