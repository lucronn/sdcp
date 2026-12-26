# Timing the flap

The selected contest notebook scored zero on a 30-second one-button flight course. The trial read the bird and both pipe rims from the camera and scored **four gates in one life**. At **25.65 seconds** the original game counter changed from 3 to 4. The participant sent the documented flap key on a chosen organizer frame. [Side-by-side recording](../../media/practice-demos/flapping-gaps/timing-the-flap.mp4) · [Camera and action results](results.json)

| Course | Viewport | Previous | Trial |
| --- | --- | ---: | ---: |
| Development, repaired restart | 800 × 600 | 0 | 4 |
| New seed and viewport, repaired restart | 900 × 680 | 0 | 0 |
| Independent original game | 800 × 600 | 0 | 0 |

The target was three gates in a single life on each course. The independent game stayed at its opening screen. In the taller viewport, the trial restarted the bird but missed the first gate. This notebook is an experimental build. The results are local organizer practice. [Issue 290](https://github.com/lucronn/sdcp/issues/290)

## The restart repair

Both notebooks first saw the original game after the bird had already hit the ground. Its documented R key cleared the terminal overlay. The upstream restart handler did not schedule the next animation frame. We kept both original zero-score recordings, then added one call to resume the animation and reran both sides on the same repaired fixture. The independently authored game ran unmodified. [Original restart handler](https://github.com/tadashi6x6/fantastic-potato/blob/9f51c0ddc71e4fb95023580a64fda4df9929d413/index.html#L163-L195) · [Exact fixture change](repair_restart.py) · [Independent game](https://github.com/uselessbruh-stack/ub-flappy/tree/3eb3af6c42997aad744aff25dc29c3be98fd4844)

## Reproduction

Download the selected parent source from the [previous release](https://github.com/lucronn/sdcp/releases/tag/numbered-picture-reuse). Run `python build.py PARENT_SOURCE ORGANIZER_KIT OUTPUT` to build the trial, compile its seven native helpers and run its installed tests. All **954 tests passed**. [Package hashes](package.json)

Run `python prepare.py dev ORGANIZER_KIT ORIGINAL 800 600`, then `python repair_restart.py ORIGINAL REPAIRED`. For the independent game, use `transfer` with `prepare.py` and play the original. Use the [camera recorder](../unfamiliar-paddle/play.py) for 0.5 minutes with the game label `course`. The development, viewport and transfer dates were 2031-02-01, 2031-02-09 and 2031-02-15, with salts `flight-dev-v1`, `flight-hold-v1` and `flight-transfer-v1`.

The score reader rejected 25 of the 596 development frames because the counter overlapped other graphics. The original camera shows each increase and the subsequent restart. The camera archive includes earlier failed attempts. Every one of the 1,341 decision requests was reconstructed against its original wire digest and preceding input receipt. [Original cameras, source and notebook](https://github.com/lucronn/sdcp/releases/tag/flapping-gap-trial) · [Score reader](score.py) · [Evidence recount](receipts.py)
