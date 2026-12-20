# Reusing falling-piece landing scores

On two ten-minute recordings, the candidate reproduced all **5,998 moves** from the selected notebook. On Mac, placement time fell **75% and 79%**. Time in the whole falling-block controller, including reading the game picture, fell **21% and 27%**. Each board ran in previous, candidate, candidate, previous order. [All eight timing passes](timings.json) · [Original per-turn clocks](clocks.jsonl.gz) · [Registered comparison](https://github.com/lucronn/sdcp/issues/51)

On the four-CPU Linux contest VM, the same replay cut placement time **77% and 76%**. Time in the whole controller fell **10.5% and 19.6%**. Both boards met the thresholds registered before the experiment. These percentages compare the combined timed work of the two runs per notebook on each board. [Linux timing totals](linux-timings.json) · [Original Linux clocks](linux-clocks.jsonl.gz) · [Linux runtime](linux-runtime.json) · [Mac runtime](mac-runtime.json)

![The bar drops one square between two pictures. The same 17 possible landings still apply.](same-pile.png)

At 36.6 game seconds the player scored 17 landings. The bar dropped one square before the requested rotation appeared. At 36.8 seconds the pile had the same 20 occupied squares, so those 17 scores still applied. The rotation controller chose to wait. [Both original picture hashes and controls](picture.json)

The planner reuses scores only when every orientation fits entirely above the fixed pile and the bottom of the field. The current column still resolves tied placements. Near an obstruction the player searches from the actual height and checks every sideways move again. [Planner change](landing-scores.patch) · [Boundary and overhang tests](test_landings.py)

## A fresh three-minute game

Both frozen notebooks cleared **10 rows**, survived all 180 game seconds and answered **899 of 899 turns** on the December 26 practice seed. Every decision and its four pictures matched. The gateway’s median wait per reply was 2.96 ms for the selected player and 2.62 ms for the candidate. Its 95th percentile went from 5.85 to 5.02 ms in this pair. The falling-block board is a supplemental practice game run through the organizer’s gateway. The row counts come from the pictures. [Selected run](live-previous.tar.xz) · [Candidate run](live-candidate.tar.xz) · [Reconstructed rows and reply times](live.json)

The Mac and Linux ordinary builders produced the same frozen contestant. Only its falling-block cell changed. With Python 3.12+, NumPy, Pillow and the system patch command, run `python replay.py --verify-actions` to replay every decision. Run `python replay.py` to recalculate the recorded timing totals, or `python replay.py --measure fresh.jsonl.gz` to measure on another machine. [Notebook identities](identity.json)

## Four public games

The Mac candidate repeated all 596 decisions and pictures in the public race, maze, Cavebots and flight. The Linux candidate answered 583 of 596 turns on its first circuit. The selected player had answered 594. The candidate matched the maze score and bought two Cavebots buildings, but scored 166 against 169 in the race and earned $530 against $550 in flight. Both games qualified for the single paired repeat registered before play. [Original Mac circuit](mac-trial.tar.xz) · [Original Linux circuit](linux-trial.tar.xz) · [Repeat criteria](https://github.com/lucronn/sdcp/issues/51#issuecomment-7880529024)

The Linux race repeat also finished 166 to 169. The candidate missed turns at frames 8 and 12. The first different picture arrived at frame 16. The VPS also performed storage maintenance during these repeats, so the runs leave the cause of the score difference open. [Candidate race](repeats/trial-off_line.tar.xz) · [Selected player's race](repeats/control-off_line.tar.xz)

The first Linux circuit recorded where its opening race turns went. The frame 4 reply arrived in 508 ms. The agent call accounted for 497 ms of elapsed time and used 21 ms on its calling thread. By the time the organizer received the reply, frames 8 and 12 had already rendered. The same candidate's Mac frame 4 reply arrived in 9 ms. The verifier joins the original gateway clock, calling-thread clock and input receipt in `candidate_race_opening` for each host. [Opening timings and receipts](ordinary.json) · [Linux timing investigation](https://github.com/lucronn/sdcp/issues/22)

The flight repeat confirmed $550 for the candidate and $590 for the selected player. Both repeats fell short. The existing rotation notebook therefore stays selected on Mac and Linux. The candidate passed 361 project tests on Mac and 350 on Linux. [Candidate flight](repeats/trial-asteroid_capitalist.tar.xz) · [Selected player's flight](repeats/control-asteroid_capitalist.tar.xz) · [Selection criteria and outcomes](qualification.json)

I rebuilt the active notebook on each host and played a fresh six-second maze through each registry link. Both copies scored one point. Mac answered 29 of 29 turns and Linux answered 25 of 29, with zero control errors. [Verified active notebooks](selection.json) · [Mac recording](selected/mac.tar.xz) · [Linux recording](selected/linux.tar.xz)
