# Following a pictured round result

In the first hosted test, the released notebook and the candidate both won once on the wide screen and stayed on the narrow setup screen for the full minute. Both received every one of their 299 decisions per game. The candidate missed the adjacent Quit label on the wide result dialog and the New Game label on the narrow menu. I kept the released notebook.

[Camera and input receipts](camera.tar.zst) · [Score readings](results.json) · [Original wide result](first-wide-result.jpg) · [Registration](registration.md) · [Frozen candidate](https://github.com/lucronn/sdcp/issues/137#issuecomment-7957676325) · [Linux comparison](https://github.com/lucronn/sdcp/actions/runs/51102317699)

Use `zstd -dc camera.tar.zst | tar -xf -` in an empty directory, then run `python score.py PATH_TO_EXTRACTED_FILES` from this study. The scorer checks the original JPEGs, time windows, input receipts and manually read scoreboards. It does not import the player.

Both notebooks also matched on all 596 stock-game controls and pictures, and the candidate passed 587 source tests and both notebook saves. The new behavior missed the board target. [Stock checks](compatibility.json) · [Observed result-to-control times](timing.json) · [Independent scoreboard verification](https://github.com/lucronn/sdcp/actions/runs/51104771890)

The second candidate finished 21 rounds across four one-minute games. [Four-size comparison and pictured scores](scale-check/)

The third candidate finished at least six rounds on every screen. [Five-size replay and scores](grid-agreement/) · [What happened with the original one-round instructions](grid-agreement/original-brief/)
