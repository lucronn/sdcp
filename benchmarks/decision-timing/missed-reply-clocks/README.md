# Where did the half-second go?

At **frame 332**, two runs showed the same board, down to the JPEG bytes. In the first, the organizer spent **453 ms preparing the request** and the player spent **0.12 ms deciding**. In the second, preparation took **0.60 ms** and the player took **459 ms**. Each missed the next two scheduled observations. These were deliberate 450 ms waits placed on opposite sides of an ordinary contest practice exchange. [Watch the 12-second comparison](../../../media/practice-demos/missed-reply-clocks/two-late-replies.mp4) · [Original pictures and receipts](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/canvas-receipts.tar.zst)

The previous ordinary launcher reported total time. In the same test at frames 332 and 452 its totals were 454 and 457 ms. It did not retain separate participant timestamps. In an earlier unmodified game, two replies had taken 482 and 259 ms. The new evidence applies to the new runs. The cause of those earlier delays is still open. [Earlier missed observations](../../four-in-a-row/changed-disc-samples/board-region/relay-check.md) · [Registered test](registration.md)

| Mac canvas, same notebook and seed | Decisions received | Visible result | Median round trip |
| --- | ---: | --- | ---: |
| Earlier launcher, clean game | 149 | Win at frame 67 | 2.34 ms |
| Revised launcher, clean game | 149 | Win at frame 67 | 2.24 ms |
| Revised, preparation delayed first | 145 | Win at frame 67 | 2.33 ms |
| Revised, player delayed first | 145 | Win at frame 67 | 2.15 ms |
| Earlier, preparation delayed first | 145 | Win at frame 67 | 2.24 ms |

The two clean runs matched all 149 controls and 595 of 596 delivered photos. Both landed eight drops. One photo differed. Each timed pause happened after the win. A first attempt to start the calibration driver stopped during gateway setup because the driver imported the SDK before selecting the dataset directory. It delivered zero observations. [Every Mac run](mac-board.json) · [Grade the boards from the cameras](board_results.py) · [Place the known waits](delayed_game.py)

## Run it

Extract the selected player’s practice source, download its notebook into the extracted directory, and run the command below. The runner in that source records the missed-update timings described here. [Current source](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/practice-source.tar.gz) · [Current notebook](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/sdcp-contest.ipynb) · [Current release hashes](../../moving-lanes/transfer/departure-window/selection/package.json)

To reproduce the original timing study, use its archived source and the preceding notebook. [Study source](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/practice-source-v2.tar.gz) · [Study notebook](https://github.com/lucronn/sdcp/releases/download/first-matching-reader/sdcp-contest.ipynb) · [Study hashes](package-v2.json) · [Runner source changes](runner.patch)

```sh
uv run practice_notebook.py sdcp-contest.ipynb practice-run --official /path/to/competition.zip --games off_line --minutes .5
```

Look in the game's `practice.json` for `missed_reply_clocks`. When two delivered observations bracket a gap, the following row in `turns.jsonl` carries `preceding_gap_clock`. A matching action receipt, frame, game time, session and nested monotonic timestamps are needed for the split. Missing or inconsistent records are marked unavailable. A new episode starts with no pending reply. The participant overwrites one **88-byte** local file before returning. Clean runs have no extra per-turn timing records. Full profiles remain available with `--profile-decisions` and `--profile-decisions-mapped`. [Recompute intervals from native receipts](verify.py)

The SDK also permits an observation with no frame number. For that case the launcher clears its last callback slot, preserves the player’s reply and marks frame-cadence coverage unavailable when it cannot establish the grid. The new regression test calls the regular timed participant with a known frame followed by an unnumbered one. [Optional-frame handling and test](optional-frame.patch)

On the public racing game, the Mac launcher returned the same 149 controls and received the same 149 camera hashes as the earlier selected notebook’s archived run. Both scored 168 points. In separate six-second runs, both full profiling options recorded all 29 participant callbacks. [Cross-check the race](mac-race.json) · [Download and full-profile checks](installation.json) · [Compare the stock originals](stock_compare.py)

## Native qualification

On Ubuntu, the two deliberate pauses in the public racing game fell in the expected stages. Frame 76 spent **450.7 ms** preparing the request. Frame 192 spent **453.0 ms** inside the player. The clean runs returned 149 and 149 decisions and scored 168 and 168 points. On their 149 shared turns, 149 actions and 149 camera hashes agreed. [Final Ubuntu results](ubuntu-race.json) · [CI run](https://github.com/lucronn/sdcp/actions/runs/51606388642) · [Raw Ubuntu receipts](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/current-ubuntu-receipts.tar.zst)

The selected notebook’s four-game Mac circuit used **one 88-byte clock across the entire run**. It received 596 decisions and recorded 0 gaps between delivered frames. Across 596 shared turns with its archived predecessor, 596 actions and 596 camera hashes matched. The circuit retained every game’s score and actual gap evidence. [Four-game comparison](mac-circuit.json) · [Recheck the originals](circuit.py) · [Raw Mac receipts](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/current-mac-receipts.tar.zst)

The timing study’s source download rebuilt its selected notebook byte for byte, passed 797 tests with the selected player source, and ran both ordinary and delayed exchanges from the downloaded files. The development workspace passed 816 tests. Ubuntu ran 802 tests against the newer board-player source with the same runner changes. An observation with no frame number produced the same legal drop as the unwrapped player and explicitly unavailable timing coverage. [Download verification](current-installation.json) · [Unnumbered SDK input](unnumbered.py) · [All release asset digests](assets.json)

The first Linux workflow completed the clean pair, then its calibration driver expected a notebook-launch helper that the published source did not contain. It stopped before either delayed game. The corrected driver used the public subprocess entry point. Its full repeat also passed with the original numbered-frame runner. [Initial runs and first complete repeat](ubuntu-initial.json)
