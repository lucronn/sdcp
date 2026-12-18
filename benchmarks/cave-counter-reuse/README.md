# Cavebots can reuse a counter reading when its pixels match

The new contest notebook spent **8.3% less CPU on Mac and 11.7% less on Linux** making the same 768 decisions. Cavebots draws three resource counters along the bottom of the screen. The agent now keeps the last 64,800 bytes that produced those readings. When every byte matches on the next check, it already has the answer. A changed byte takes the normal path through the image reader.

| Original game pictures | Mac | Linux VM |
| --- | ---: | ---: |
| Decisions replayed | 559 | 209 |
| Times the policy checked the counters | 293 | 117 |
| Reads it could reuse | 225 | 88 |
| CPU for five complete passes, previous → selected | 2,841 → 2,604 ms | 2,172 → 1,918 ms |
| Paired passes that improved | 5 of 5 | 5 of 5 |

Each pass started with a fresh agent. The two notebooks took turns going first on each original JPEG. The timings include decoding, counter reads, checks on the game board and the calls that simply returned a wait. The independent verifier also rebuilds the full-sized HUD from each original RGB strip and reads the three fields.

## What happened in the game

Both machines ran the released notebook through all four public games for 30 seconds each. Every game received all 149 expected pictures. In separate Cavebots comparisons, the old and new notebooks produced identical pictures and moves at all 149 decisions on each host. The median Linux gateway round trip went from 10.15 to 9.83 ms in that pair. The per-thread CPU result above comes from the controlled replays.

![Two game frames with identical resources; the first clicks and the second waits. Below them is the enlarged iron counter.](comparison.png)

The agent clicked on frame 1,416 and waited on frame 1,424. Both pictures show **13 iron**. Both notebooks read **19**. I verified the same printed crop in 32 original frames. Supplying the correct value on the 16 affected reads in an offline diagnostic changed zero of the 559 moves. The same input mask appears another 152 times in four earlier ten-minute records. [Original iron pictures](iron-pictures.tar.xz) · [Diagnostic result](iron-counterfactual.json)

## Reproduce the result

Run `python3 check.py` from this directory with Pillow installed. It reads the retained RGB bytes, checks every recorded move and recalculates the CPU result, the game outcomes and the notebook choice. The selected notebook begins `c0e60bc61da8`. [Recorded results](results.json) · [Code change](counter.patch) · [Frozen source and notebook hashes](frozen.json) · [Issue #19](https://github.com/lucronn/sdcp/issues/19)
