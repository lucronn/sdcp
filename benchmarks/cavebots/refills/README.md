# Buying a building when the energy arrives

Cavebots can leave the pointer over an unaffordable construction offer for several seconds. In the previous replay the agent clicked away at the very moment it could afford a smelter. The revised notebook saw the same picture, bought it, and the game deducted five stone 0.4 seconds later. [Four original frames and input receipts](first-purchase.json) · [Original missed offer](../reconciliation/later-offer/5012.jpg) · [Experiment tracker](https://github.com/lucronn/sdcp/issues/7)

The change remembers the offer until the site’s next scheduled inspection. Before buying, it reads the label, recipe and all three balances from a fresh game picture. A moved pointer, interrupted input history or expired offer clears the memory. The controller can keep mining while the building remains unaffordable. [Controller change](refill.patch)

## Reproduce the comparison

Install Pillow and run `python benchmarks/cavebots/refills/verify.py --first-purchase` from the repository root to check the smelter purchase. The four complete runs use the same dig and purchase rules. An excavation requires two consecutive pictures that show both a changed target and a higher stone balance. A building requires an accepted purchase followed by the exact stone deduction before another input.

The previous notebook is the control. The other three try the same purchase change with the existing dig reader, with two-picture dig confirmation, and with that confirmation plus the corrected stone counter. The win condition was set before scoring. A candidate needed more verified digs than the control, at least as many buildings, a verified purchase after a pictured refill, complete observations and zero errors. [Frozen notebook identities](notebooks.json) · [Previous mining experiment](../reconciliation)
