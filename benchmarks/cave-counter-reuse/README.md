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

In full ten-minute Mac games, the two notebooks received **2,999 identical pictures**, returned **2,999 identical moves** and recorded the same 599 seconds of continuous battle on screen. Each finished 46 verified digs and built ten structures. [Ten-minute results and frame numbers](full-results.json) · [Dig and purchase pictures](ten-minutes/event-pictures.tar.xz)

![Two game frames with identical resources; the first clicks and the second waits. Below them is the enlarged iron counter.](comparison.png)

The agent clicked on frame 1,416 and waited on frame 1,424. Both pictures show **13 iron**. Both notebooks read **19**. I verified the same printed crop in 32 original frames. Supplying the correct value on the 16 affected reads in an offline diagnostic changed zero of the 559 moves. The same input mask appears another 152 times in four earlier ten-minute records. [Original iron pictures](iron-pictures.tar.xz) · [Diagnostic result](iron-counterfactual.json)

## Reproduce the result

Run `python3 full_game.py` to replay the ten-minute evidence check. The regular recorder counted 41 digs and nine buildings in each game. It read 18 stone as 10 on the picture before a smelter purchase. The two original pictures show the balance falling from 18 to 13, and the game accepted the purchase input between them.

![Before and after the purchase, the pictured stone balance fell from 18 to 13.](smelter-confirmation.png)

I checked each run's own input receipts. An earlier study retained tile and counter pixels from the same game. Of its 2,999 pictures, 2,971 matched the new JPEGs byte for byte. Re-reading matching pixels confirmed five more digs and the smelter in each game. At one click the original JPEG differed, so the audit uses the current recorder's starting tile and balance. Both confirmation pictures for that dig match the retained source JPEGs. [Event-by-event audit](review_events.py) · [Iron digit issue](https://github.com/lucronn/sdcp/issues/20)

Run `python3 check.py` from this directory with Pillow installed. It reads the retained RGB bytes, checks every recorded move and recalculates the CPU result, the game outcomes and the notebook choice. The selected notebook begins `c0e60bc61da8`. [Recorded results](results.json) · [Code change](counter.patch) · [Frozen source and notebook hashes](frozen.json) · [Issue #19](https://github.com/lucronn/sdcp/issues/19)
