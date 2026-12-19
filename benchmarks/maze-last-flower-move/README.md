# The last move to catch a flower

The July maze player sometimes has two turns left to catch a moving flower. For each place the flower could go, the trial counts the open squares from which the player could catch it on the last move. It reuses that count when another route leads to the same situation. The original and new calculations gave exactly the same answers on all 33,124 player and flower positions in one pictured room and on 161 positions across small test rooms. The existing 32 maze tests passed. [Change](last-catch.patch) · [Room checks](cases.json) · [Test run](mac-existing.txt)

I recorded a fresh 30-second July practice through the organizer's ordinary game interface. The original navigator saw 125 different pictures across 149 turns and asked about a flower 23 times. Both versions reproduced every control, including its parameters, and all 23 flower decisions in order. [Organizer receipts](capture.json.gz) · [Replay check](replay.json) · [Download the original pictures and inputs](https://github.com/lucronn/sdcp/releases/download/maze-last-flower-inputs/maze-last-flower-inputs.tar.xz) · [File size and SHA-256](asset.json)

On Mac the 23 flower decisions used **14.52% less CPU** and finished **15.93% sooner**. Running the whole navigator on all 149 turns used **2.89% more CPU** and took **3.27% longer**. The target was at least 15% less flower-decision CPU on each host. Each number is the median of seven paired comparisons with alternating run order. Each version starts in a fresh process with an empty board cache. [Target recorded before timing](https://github.com/lucronn/sdcp/issues/36#issuecomment-7862508140) · [Mac pairs](mac-pairs.json)

On Linux the 23 flower decisions used **1.83% less CPU** and finished **8.14% sooner**. The whole navigator used **0.39% more CPU** and took **0.48% longer**. Linux reproduced all 149 controls and passed the same 32 existing tests. Both hosts missed the flower CPU target. [Linux pairs](linux-pairs.json) · [Linux tests](linux-existing.txt)

Run `python check.py mac` or `python check.py linux` with Polars installed to check the reported percentages against the raw pairs, organizer records and action hashes. [Capture](capture.py) · [Replay](verify_replay.py) · [Timing program](bench.py) · [Notebook identities](identity.json)

## Where a turn spends its CPU time

Across three fresh Mac replays of the original notebook, reading the pictured scene took **95.4%** of the navigator thread's CPU time. JPEG decoding accounted for **51.4%** and resizing the board for **34.2%**, both included in the scene total. Flower decisions accounted for **0.8%**. Each replay returned the same 149 controls. The percentages are medians of three separately instrumented runs. [Stage timings](mac-stage-summary.json) · [Individual calls](mac-stage-costs.json.gz) · [Profiler](stage_costs.py)

The same three replays on Linux put **40.5%** of navigator CPU in JPEG decoding and **45.0%** in board resizing. Flower decisions took **0.9%**. Each notebook also reproduced the recorded sequence of inputs, parameters and answers for all 23 flower calls on Linux. [Linux stage timings](linux-stage-summary.json) · [Individual calls](linux-stage-costs.json.gz) · [Shared replay result](replay.json)

In the fresh Mac four-game circuit the trial delivered **596 of 596** decisions. Every starting picture and control matched the earlier 4,266-point notebook through the end of all four games. [Circuit](circuits/mac-candidate.json) · [Organizer records](circuits/mac-candidate.tar.gz)

## What happened at the slow Linux turn

The original 4,266-point notebook once took **181.896 ms** to return a right arrow on a particular maze picture. The next turn was missing. In a fresh run of the same notebook the identical picture and right arrow appeared one turn later, at frame 516. The reply took **125.040 ms**. The player occupied 119.447 ms of that interval, including 54.692 ms on its calling thread's CPU. The next turn arrived. The older run recorded only the round trip. [Original picture and historical timings](../maze-intercept-exit/linux-frame-512.json) · [Fresh two-sided clocks](circuits/linux-parent.json)

The fresh original notebook delivered **590 of 596** across four Linux games. It missed three earlier maze turns and three racing turns. The timing varied even within the racing game. Its frame 504 reply used 9.768 ms inside the player out of 173.234 ms end to end. [All six missing turns and their receipts](circuits/linux-parent.json) · [Raw organizer and callback records](circuits/linux-parent.tar.gz)

The trial delivered **593 of 596** on Linux. Its right arrow on the original frame 512 picture took **41.926 ms** and the next turn arrived. Two turns later, on a different picture, the reply took **180.202 ms** and frame 524 was missing. Cavebots missed frames 8 and 16. Racing and asteroid flight each delivered all 149 decisions. I kept the selected notebook. The trial missed the CPU target on both machines and the Linux circuit still lost decisions. [Trial circuit](circuits/linux-candidate.json) · [Original game records](circuits/linux-candidate.tar.gz)
