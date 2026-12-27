# Reading the pictured Play button

On both archived Ubuntu openers the first color notebook skipped. The revision read the printed action inside the filled control and selected its center. It also selected the intended control on both Mac openings. The test exercises the extracted contestants' ordinary decision method on the archived first pictures. It also rejects misleading text such as “Skip today's puzzle” and ambiguous pairs of start buttons. [Original image hashes and both decisions](archived-openers.json) · [Test cases](test_menu_label.py)

The frozen package passed 1,007 installed-source tests. The two new live course dimensions were registered before play. [Frozen notebook and source digests](package.json) · [Fresh-course protocol](protocol.md)

## Time to read the opening

Both players read the same four archived pictures on one Apple Silicon Mac. Each time includes JPEG decoding and choosing what to do. Each row is the median of 21 alternating pairs with both players already loaded. Transport and process startup are outside the measurement. The revision still opens the full image to find the button. Checking the lettering takes only the area around the label, sometimes at several sizes. [Timing protocol](cost-protocol.md) · [All timings and dimensions](decision-cost.json)

| Opening picture | Previous CPU | Revised CPU | Pixels checked for text, previous → revised |
|---|---:|---:|---:|
| Mac wide | 11.4 ms | 7.1 ms | 571,200 → 9,358 |
| Ubuntu wide | 23.4 ms | 7.5 ms | 1,713,600 → 15,691 |
| Mac narrow | 8.4 ms | 6.3 ms | 375,440 → 9,358 |
| Ubuntu narrow | 15.6 ms | 6.9 ms | 1,126,320 → 15,691 |

On the original Ubuntu wide picture the revised player also followed a relocated button. It withheld its click when the label was blank, said “View results”, or appeared on two buttons. These were edits to the archived picture, tested separately from live play. [Five altered-picture checks](changed-buttons.json) · [Reproduce the edits](changed_buttons.py)

## Two fresh boards on each host

Both contestants received the same opening picture in each pair. On Ubuntu the previous reader skipped all 149 decisions in each game. The revision clicked once, saw the board at 0.90 seconds in landscape and 0.85 seconds in portrait, and made 23 independently confirmed tile choices on each. Both games ended with three lives. The last contact in each was on the correct tile, but the recording ended before a distinct, settled grid could confirm it. The final Ubuntu counters show rounds 24 and 25. [Ubuntu records](ubuntu-results.json) · [Eight final screens](final-screens.png) · [17-second comparison](../../../media/practice-demos/odd-color-tiles/reading-the-play-button.mp4)

On Mac both notebooks reached round 25 with three lives. Each had 24 confirmed choices on the landscape board and 23 on portrait, where the last contact had no settled successor in time. All eight Mac and Ubuntu games received 149 decisions, with a delivery receipt for each of the first 148. [Mac records](mac-results.json) · [How each choice was checked](outcomes.py)

The first Ubuntu workflow stopped before play because the benchmark and the package builder both imported a module named `courses`. Renaming the benchmark module let the runner build the original frozen notebook unchanged. Ubuntu passed its 1,007 installed-source tests and ran the four games. [First runner](https://github.com/lucronn/sdcp/actions/runs/52063404827) · [Completed runner](https://github.com/lucronn/sdcp/actions/runs/52063660728) · [Uploaded artifact digest](ubuntu-receipt.json)

## Other games and the Kaggle copy

The revision matched every one of the previous selection's 596 controls across all four public starters. Every scheduled decision arrived on the first run. It separately reproduced all 299 controls from the four-ring solution and all 149 from the independent circle game. The normal development build reproduced all 149 controls on the new Mac landscape board. [Starter records](public-starters.json) · [Ring replay](ring-replay.json) · [Circle replay](circle-replay.json) · [Development build](working-source.json) · [Development replay](working-landscape.json)

Kaggle completed a private, offline CPU run of version 1. Its downloaded notebook reproduced 447 of 447 controls across the two Mac boards and the circle game. Its ordinary save generated a placeholder row. A leaderboard score requires Kaggle's ranked evaluation. [Kaggle receipt](kaggle/hosted.json) · [Landscape](kaggle/landscape-replay.json) · [Portrait](kaggle/portrait-replay.json) · [Circles](kaggle/circles-replay.json)

## Reproduce the measurements

Use Python 3.12 with NumPy, Pillow and Polars. Extract either four-game archive into an empty directory and run `python outcomes.py DIRECTORY` to check the original game images, click receipts and organizer outputs. Run `python qualify.py` in this folder to check the published scorecards. The public starter comparison driver and per-image timing procedure are also included. [Five archive hashes](archives.json) · [Course and replay checks](qualification.json) · [Public starter driver](public_circuit.py) · [Timing procedure](decision_cost.py)
