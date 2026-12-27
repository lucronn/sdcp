# Can a battery pay for the wait?

The [last maze](../flower-return/series-results.json) ended four runs at zero charge. On the third attempt, I reached floor five with exactly enough battery to see it.

On the prior visit to floor three the player spent a turn against a wall to bring a moving flower within reach. On a retry it had more charge before a battery. The battery caps the counter at 49. Could it wait before the refill, get the same 49 and keep the extra unit later?

I changed the retry planner to check the price of moving an observed wait. It requires a matching prefix on a previous crossing, a full harvest, a visible wall, an unmet reserve target, and enough time to verify the landing. Reprice the remaining route with the wait moved before the battery. Require better arrival charge and the same stationary exit plan. Send just one arrow. [Change](wait.patch) · [Tests](test_early_wait.py)

## First comparison

Freeze the [trial](package.json) against the [selected notebook](../../ring-stacking/brief/selection.json). The first 671 decisions match on the selected Ubuntu recording. At 134.4 seconds the trial chooses Right into a wall instead of Down. This comparison stops at that decision. [Replayed choice](prefix.json)

Use the original 240-second November 28, 2035 practice game and the first new Mac and Ubuntu clocks. Require the same seed and opening, the common picture at the Ubuntu fork, one lost unit in place, a return to 49 at the next battery, at least 28 charge on the following floor four, and floor five with positive charge on the same attempt. Require a pictured peak above 36, a verified 1,199 replies and 1,198 follow-up receipts per game. Check the hosts independently and report any disagreement. Keep the selected release until broader games, stock checks and hosted verification pass.

Build with `python -B build.py practice-source.tar.gz kit trial` using the [selected source archive](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) and the public organizer kit. Run `python -B replay.py selected trial/installed kit selected` to reconstruct the first change.
