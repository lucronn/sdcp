# Buying a building when the energy arrives

Cavebots can leave the pointer over an unaffordable construction offer for several seconds. In the previous replay the agent clicked away at the very moment it could afford a smelter. The revised notebook saw the same picture, bought it, and the game deducted five stone 0.4 seconds later. [Four original frames and input receipts](first-purchase.json) · [Original missed offer](../reconciliation/later-offer/5012.jpg) · [Experiment tracker](https://github.com/lucronn/sdcp/issues/7)

The change remembers the offer until the site’s next scheduled inspection. Before buying, it reads the label, recipe and all three balances from a fresh game picture. A moved pointer, interrupted input history or expired offer clears the memory. The controller can keep mining while the building remains unaffordable. [Controller change](refill.patch)

## Ten minutes per notebook

| Ten minutes on the same cave | Verified digs | Buildings | Ambiguous clicks | Verified refill purchases |
| --- | ---: | ---: | ---: | ---: |
| Previous notebook | 40 | 9 | 53 | 0 |
| Previous + refill check | 40 | 9 | 53 | 0 |
| Two-picture digs + refill check | 73 | 7 | 6 | 1 |
| Two-picture digs + corrected counter + refill check | 90 | 8 | 4 | 0 |

The notebook that bought the smelter went from **68 to 73 verified digs** and from **5 to 7 buildings** against its own previous run. I kept the previous notebook. To ship, a trial needed a verified refill purchase, more than 40 digs and at least 9 buildings. Adding the refill check never changed a move in 2 of the three policy variants. All **11,996 scheduled observations** arrived with zero game or input errors. Each notebook showed at least 599 seconds of uninterrupted battle. These are local practice measurements. [Full selection](results.json) · [Four-game check](four-game)

![The pictured purchase and exact resource deduction](purchase.png)

## Reproduce the comparison

Install Pillow and run `python benchmarks/cavebots/refills/verify.py` from the repository root to replay the complete comparison. Use `--first-purchase` to check just the matched purchase. The four complete runs use the same dig and purchase rules. An excavation requires two consecutive pictures that show both a changed target and a higher stone balance. A building requires an accepted purchase followed by the exact stone deduction before another input.

The previous notebook is the control. The other three try the same purchase change with the existing dig reader, with two-picture dig confirmation, and with that confirmation plus the corrected stone counter. The win condition was set before scoring. A candidate needed more verified digs than the control, at least as many buildings, a verified purchase after a pictured refill, complete observations and zero errors. [Frozen notebook identities](notebooks.json) · [Previous mining experiment](../reconciliation)

## Why 57 matters

In the three preceding trials the last dig changed the tile and left the counter at 57. Independent OCR read 57 from each original final picture. The game reader saw two touching digits as one character and returned no value. Across the three runs, **1,237 pictures** after the last input contained that exact unreadable digit shape. In the longest case, the agent issued no further input for **118.4 game seconds**. [Frame counts and original hashes](prior-terminal.json) · [Final picture](../reconciliation/corrected/cave-battle-11996.jpg) · [Next experiment](https://github.com/lucronn/sdcp/issues/8)
