# Waiting for the last Tetris shift

On two fresh 90-second boards, my released Tetris player cleared **4 rows**. Reading the next piece and waiting for the screen to catch up on the last sideways move cleared **11**. Reading the next piece alone cleared **2**. [Watch the fresh boards](fresh-boards.mp4) · [Final in-game counters](final-counters.png) · [Measured results](results.json)

| Board | Released player | Released + timing | Preview | Preview + timing |
| --- | ---: | ---: | ---: | ---: |
| Original, 60 seconds | [3](../preview/first-parent/game.tar.xz) | [3](known-single-timed/game.tar.xz) | [2](../preview/first-trial/game.tar.xz) | [3](known-preview-timed/game.tar.xz) |
| Fresh A, 90 seconds | [0](fresh-a-single/game.tar.xz) | [4](fresh-a-single-timed/game.tar.xz) | [0](fresh-a-preview/game.tar.xz) | [4](fresh-a-preview-timed/game.tar.xz) |
| Fresh B, 90 seconds | [4](fresh-b-single/game.tar.xz) | [2](fresh-b-single-timed/game.tar.xz) | [2](fresh-b-preview/game.tar.xz) | [7](fresh-b-preview-timed/game.tar.xz) |

Each row count links to its original game. All **4,788 of 4,788** scheduled turns received replies, with zero action errors, refusals or drops. Two piece landings could not be reconstructed from consecutive pictures, one in the original preview game and one in the revised preview game on fresh B. All twelve independently counted row totals match the games’ final counters.

Only the preview player with revised timing met the registered Tetris criteria. Timing alone lost two rows on fresh B. On the original board both revised players first waited at **10.6 seconds**, after 52 identical decisions. I selected the revised preview notebook after its release checks. [Download the notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-tetris-input-timing) · [Selection rule](registration.md) · [Experiment record](https://github.com/lucronn/sdcp/issues/98)

## Release checks

On the older board the timing change produced five fewer presses in 899 recorded turns, so I played both notebooks there for three minutes. Both cleared **8 rows** and finished with the game still running. The revised player reached its second row 17 seconds sooner. [Watch the older board](plain-board.mp4) · [Released game](qualification/plain-single.tar.xz) · [Revised game](qualification/plain-preview-timed.tar.xz) · [Pictures that verify each row](qualification/plain.json)

Both Breakout players started at 1.0 seconds, first removed a brick at 4.65 seconds and had 13 bricks off the wall at the end. Each answered all 149 turns. [Paired measurements](qualification/breakout.json) · [Released game](qualification/breakout/single/game.tar.xz) · [Revised game](qualification/breakout/preview-timed/game.tar.xz)

I then played the four standard games for 30 seconds each with both notebooks. All **596 controls and 596 screen images** matched, along with all four measured outcomes. [Four-game scorecards](qualification/stock.json) · [Released notebook’s records](qualification/stock/single/) · [Revised notebook’s records](qualification/stock/preview-timed/)

The installed notebook played the original Tetris board again. The control and the picture at each of the 299 decisions matched the trial, and it cleared the same three rows. The rebuilt and selected source trees each passed 504 tests with the native helpers compiled. [Installed game](qualification/installed/game.tar.xz) · [Comparison](qualification/installed.json) · [Selection receipt](qualification/selected.json) · [Source archive](qualification/practice-source.tar.gz) · [Selected source tests](qualification/selected-suite.txt)

## The sixth left press

I replayed every decision in the Tetris game that lost a row. The notebook kept choosing column 3 for the falling piece. At 48 seconds the game had acknowledged five left presses, and the picture showed only four columns of travel. The notebook pressed left again. The next picture showed the piece in column 3. Four pictures later it was in column 2.

[Watch the 18-second replay](sixth-press.mp4) · [Read the measured columns and original picture hashes](approach.json) · [Original game archive and receipts](../preview/first-trial/)

The column follows the piece’s left edge, counting from one. I replayed all 299 replies through the frozen notebook and checked its intended landing against the occupied squares in the original JPEGs. The replay holds three pictures so the extra press and the overshoot are visible. The game clock on the film gives their original times. [Independent check](audit.py) · [Film renderer](approach_film.py)

I registered two revised players to test whether waiting one decision for an acknowledged shift helps. One uses the current piece alone. The other also reads the next piece. [Test order and thresholds](registration.md) · [Follow the experiment](https://github.com/lucronn/sdcp/issues/98)

## Reproducing the comparison

The two original 60-second controls come from the [first preview experiment](../preview/). I ran both revised players on that original board and all four notebooks on each of two new 90-second boards. The second fresh board used a different seed, a smaller viewport and the opposite order. Dates in the registration are inputs to the organizer’s seed. The organizer gave the contestants JPEGs and input receipts. A separate scorer reconstructed cleared rows from pictures on either side of a landing. The fixture supplies no numeric organizer score. [Source game and file hashes](../../source.json) · [Registered order and notebook hashes](registration.md)

The two timing revisions contain the same change to the falling-block module. A player waits one decision when it is one column short, one acknowledged press is still missing from the picture, and the same piece has already traveled toward the same target. The player checks the held key and the input receipt. [Current-piece patch](single/falling_blocks.py.patch) · [Preview patch](preview/falling_blocks.py.patch) · [Missing and stale evidence tests](test_horizontal.py)

From the [court benchmark directory](../), use Python with NumPy, Pillow and Polars installed. The commands rebuild all three trial notebooks from the published release and compare every recorded decision, original picture hash, reconstructed row and Parquet receipt with the results.

```sh
curl -fL -o release.ipynb https://github.com/lucronn/sdcp/releases/download/bounded-racing-car-search/sdcp-contest.ipynb
python rebuild.py release.ipynb preview.ipynb --study preview
python rebuild.py release.ipynb single-timed.ipynb --study horizontal-steps/single
python rebuild.py preview.ipynb preview-timed.ipynb --study horizontal-steps/preview
python horizontal-steps/audit.py release.ipynb single-timed.ipynb preview.ipynb preview-timed.ipynb --check
python horizontal-steps/verify_qualification.py
```

The same audit runs on Linux in [GitHub Actions](https://github.com/lucronn/sdcp/actions/workflows/nested-tetris-court.yml). The two frozen practice source trees also ran their full native-helper suites on the Mac. [Current-piece test output](single/source-tests.txt) · [Preview test output](preview/source-tests.txt)
