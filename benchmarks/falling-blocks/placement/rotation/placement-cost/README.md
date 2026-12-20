# Reusing falling-piece landing scores

On two ten-minute recordings, the candidate reproduced all **5,998 moves** from the selected notebook. On Mac, placement time fell **75% and 79%**. Time in the whole falling-block controller, including reading the game picture, fell **21% and 27%**. Each board ran in previous, candidate, candidate, previous order. [All eight timing passes](timings.json) · [Original per-turn clocks](clocks.jsonl.gz) · [Registered comparison](https://github.com/lucronn/sdcp/issues/51)

![The bar drops one square between two pictures. The same 17 possible landings still apply.](same-pile.png)

At 36.6 game seconds the player scored 17 landings. The bar dropped one square before the requested rotation appeared. At 36.8 seconds the pile had the same 20 occupied squares, so those 17 scores still applied. The rotation controller chose to wait. [Both original picture hashes and controls](picture.json)

The planner reuses scores only when every orientation fits entirely above the fixed pile and the bottom of the field. The current column still resolves tied placements. Near an obstruction the player searches from the actual height and checks every sideways move again. [Planner change](landing-scores.patch) · [Boundary and overhang tests](test_landings.py)

## A fresh three-minute game

Both frozen notebooks cleared **10 rows**, survived all 180 game seconds and answered **899 of 899 turns** on the December 26 practice seed. Every decision and its four pictures matched. The gateway’s median wait per reply was 2.96 ms for the selected player and 2.62 ms for the candidate. Its 95th percentile went from 5.85 to 5.02 ms in this pair. The falling-block board is a supplemental practice game run through the organizer’s gateway. The row counts come from the pictures. [Selected run](live-previous.tar.xz) · [Candidate run](live-candidate.tar.xz) · [Reconstructed rows and reply times](live.json)

The Mac and Linux ordinary builders produced the same frozen contestant. Only its falling-block cell changed. With Python 3.12+, NumPy, Pillow and the system patch command, run `python replay.py --verify-actions` to replay every decision. Run `python replay.py` to recalculate the recorded timing totals, or `python replay.py --measure fresh.jsonl.gz` to measure on another machine. [Notebook identities](identity.json)
