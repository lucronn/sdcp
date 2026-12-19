# The last move to catch a flower

The July maze player sometimes has two turns left to catch a moving flower. For each place the flower could go, the trial counts the open squares from which the player could catch it on the last move. It reuses that count when another route leads to the same situation. The original and new calculations gave exactly the same answers on all 33,124 player and flower positions in one pictured room and on 161 positions across small test rooms. The existing 32 maze tests passed. [Change](last-catch.patch) · [Room checks](cases.json) · [Test run](mac-existing.txt)

I recorded a fresh 30-second July practice through the organizer's ordinary game interface. The original navigator saw 125 different pictures across 149 turns and asked about a flower 23 times. Both versions reproduced every control, including its parameters, and all 23 flower decisions in order. [Organizer receipts](capture.json.gz) · [Replay check](replay.json) · [Download the original pictures and inputs](https://github.com/lucronn/sdcp/releases/download/maze-last-flower-inputs/maze-last-flower-inputs.tar.xz) · [File size and SHA-256](asset.json)

On Mac the 23 flower decisions used **14.52% less CPU** and finished **15.93% sooner**. Running the whole navigator on all 149 turns used **2.89% more CPU** and took **3.27% longer**. The target was at least 15% less flower-decision CPU on each host. Each number is the median of seven paired comparisons with alternating run order. Each version starts in a fresh process with an empty board cache. [Target recorded before timing](https://github.com/lucronn/sdcp/issues/36#issuecomment-7862508140) · [Mac pairs](mac-pairs.json)

Run `python check.py mac` with Polars installed to check the reported percentages against the raw pairs, organizer records and action hashes. [Capture](capture.py) · [Replay](verify_replay.py) · [Timing program](bench.py) · [Notebook identities](identity.json)

## Where a turn spends its CPU time

Across three fresh Mac replays of the original notebook, reading the pictured scene took **95.4%** of the navigator thread's CPU time. JPEG decoding accounted for **51.4%** and resizing the board for **34.2%**, both included in the scene total. Flower decisions accounted for **0.8%**. Each replay returned the same 149 controls. The percentages are medians of three separately instrumented runs. [Stage timings](mac-stage-summary.json) · [Individual calls](mac-stage-costs.json.gz) · [Profiler](stage_costs.py)

In the fresh Mac four-game circuit the trial delivered **596 of 596** decisions. Every starting picture and control matched the earlier 4,266-point notebook through the end of all four games. [Circuit](circuits/mac-candidate.json) · [Organizer records](circuits/mac-candidate.tar.gz)
