# When to leave a flower for the stairs

The same notebook matched the highest of the earlier scores on three known maze boards. Each ten-minute game delivered all **2,999 decisions** with clean controls. [November and July protocol](protocol.md) · [June protocol](june-protocol.md)

| Practice board | Installed player | Earlier trial | New player |
| --- | ---: | ---: | ---: |
| November 11 | 3,692 | 3,640 | **3,692** |
| July 23 | 3,577 | 4,266 | **4,266** |
| June 15 | 9,828 | 9,744 | **9,828** |

![Original game pictures with the acknowledged arrows, and the three measured scores on each board](two-boards.png)

**November.** With eight charge left on floor 11, the previous trial went right. The new player went down from the same picture. Four arrows later its food rose from 14 to 15. On floor 13 it chased again. It finished that floor with one more food than the previous trial and kept that lead through floor 52, worth **52 points**. All 2,999 pictures and actions matched the installed player. [Reconciled decisions and timings](november.json) · [Original game](november.tar.xz)

**July.** On floor 49 the installed player went left for a flower and ran out of charge. The new player went down, reached a battery with three charge left, and entered floor 50 with seven. It peaked on floor 54 with 79 food, **689 points above the installed player**. All 2,999 pictures and actions matched the earlier July high. [Reconciled decisions and scores](july.json) · [Original game](july.tar.xz)

**June.** The new player went right on floor 27. Four accepted arrows later the food counter rose from 34 to 35. It kept a one-food lead over the earlier trial through floor 84, worth **84 points**. The installed player also scored 9,828. The two took different turns on floor 28, then matched on all of the final 1,920 pictures and actions. [June route and score comparison](june.json) · [Original game](june.tar.xz)

On November’s **2,327 matching changed screens**, the local organizer received the new player's reply in a median **8.2 ms**, versus **10.5 ms** for the installed player. The 95th percentiles were 10.34 and 19.45 ms. Each notebook ran separately on the same Mac. The clock includes request preparation, the notebook and the local relay. [Paired timing calculation](verify.py) · [Earlier controlled reader benchmark](../../../)

The two July battery messages briefly covered the same floor tile. The single-picture reader called it a wall on four frames. Pictures immediately before and after each message show floor. The player, rewards, stairs and counters agree throughout the retained sequence. [Original before, pickup and after pictures](pickup-message.png) · [Four recorded discrepancies](july.json)

The native builder reproduced the frozen notebook with six helpers on both hosts. The Mac suite passed **369 tests** and Linux passed **355**. Across four games on each host, with timing instrumentation on and off, the notebook delivered **2,384 of 2,384 turns** and held the installed player's outcomes in all 16 games. The ordinary Linux run also matched the earlier three-move trial on every game. [Build receipts](builds.json) · [All 16 games](cross-games.json) · [Same-host Linux comparison](linux.json) · [Registered cross-game checks](cross-game-protocol.md)

Run `python verify.py november`, `python verify.py july` or `python verify.py june` with Pillow and Polars to recheck the original JPEGs, screen layouts, Parquet files and controls. The two older July archives recorded opening hashes. The verifier authenticates the new run’s matching opening bytes against each older ledger. Run `python cases.py` to replay the four registered component choices. [Rule exported from the frozen notebook](policy_rule.py)

The public practice kit returned an unavailable official score and wrote zero in the score file. The table reports the visible game scores. The frozen player beat the installed notebook on April 24 and September 16, then lost April 17 by 52 points. The installed notebook stays selected. [Qualification results](qualification/) [Practice score reporting](../../../../../../submission-output/) · [Remaining qualification and reserved dates](remaining-qualification.md)
