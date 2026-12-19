# Taking the last stair arrow one decision earlier

The July maze player reached floor four in **0.6 game seconds**, down from **0.8**. Two 30-second practices ran in sequence on the same Linux VM. The players started the crossing on the exact same game picture, pressed down and left, and found the same 600-tile board with three food and 16 charge. The trial sent left one 0.2-second decision earlier. The arrival JPEGs differ, and the visible board and counters agree. [Both original crossings](linux-pair.json) · [Criteria registered before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7860550775)

![The original selected and trial pictures 0.6 seconds after the first arrow](same-stairs.png)

The selected notebook waited for the first step to appear before sending left on this route. The trial can send it while the old picture is still on screen if both route calculations agree on the last two steps and the previous input was received on time. It still checks the new board. A nearby reachable flower, a different preferred route or a changed picture can cancel the early key. [Participant change](stairs.patch) · [Notebook identities](identity.json) · [Five regression cases](test_policy.py)

Each short game delivered 148 of 149 scheduled decisions. The selected run missed the decision at 26.2 seconds and the trial missed the one at 26.0. Both were after the measured crossing. Both had zero action errors. The July run establishes one faster crossing. Full scores, delivery and ordinary four-game checks are still required for selection. [Selected game and original pictures](linux-selected) · [Trial game and original pictures](linux-trial)

In earlier selected games the same two-step pattern appeared on 23 fully pictured April crossings, 15 in July and five in the covered September prefix. All took 0.8 game seconds. One additional April approach lacked a complete arrival picture in the verification window. The preliminary July count was 14. Replaying the final guard found one more qualifying crossing. Mac and Linux reproduced the first changed control at 137.4, 22.6 and 103.8 game seconds respectively for April, July and September. [Verified windows](archive.json) · [First changed controls](mac-first.json)

An earlier flower study covered 2,744 moves with equal visible flower counts. Of 6,373 individually resolved flower positions, 167 began next to a battery. None landed on it. Changing that assumption in the forecast left every final control unchanged across all 2,999 April and 2,999 July inputs and the 1,034 covered September inputs. [Flower movement survey](motion.json)

With Pillow and Polars installed, run `python live.py` to re-read both crossing ledgers, their original game pictures and their organizer receipts. Run `python archive.py` and `python motion.py` to reproduce the historical counts. The full comparison uses April 17, September 16 and July 23. Score floors are 352, 1,504 and 3,577. Each qualifying ten-minute run also needs all 2,999 decisions.

## Two ten-minute date pairs

The April pair entered the same staircase on the same picture. The trial reached floor four in **0.6 game seconds**, one decision before the selected player's 0.8-second crossing. Both arrived with six food and 26 charge, scored 352 and received all 2,999 decisions. On frame 2,748 the trial sent right while the selected notebook waited. [Full April comparison and scored pictures](full-april.json)

In September the two players saw the same starting picture on different frames. The trial began four frames later, crossed in 0.6 seconds, and arrived on the same frame as the 0.8-second selected crossing. Both entered floor 12 with 21 food and 13 charge, and both scored 1,504. The trial missed frame 84 and the selected run missed frames 5,328 and 5,332. [Full September comparison](full-september.json)

![Both participants 0.6 game seconds after starting the pictured April and September stair crossings](full-stairs.png)

The new-floor board and all four displayed counters match within each pair. The checked windows start at the earliest matching registered approach in each ledger. The April players later encountered the same setup again outside the saved picture window. The checker records which original pictures are available. [Original score and crossing images, game ledgers and Parquet rows](full) · [Verification script](dated.py)

## Time to the same score

Both April players issued the same **1,520 keypresses** in the same order and showed the same 352-point JPEG at their peak. The selected player got there at 584.4 game seconds. The trial got there at 579.0, a **5.4-second lead**. The action logs and HUD readings verify 23 faster staircase crossings with matching starting and arrival boards. Those crossings account for 4.6 seconds. Two other changes in key timing account for the remaining 0.8 seconds. Every scheduled decision arrived in both games. [All 25 timing changes](april-keys.json)

The September pair issued the same 1,051 keys to the same 1,504-point picture. The trial reached it 3.4 seconds earlier. Sixteen matched staircase crossings account for 3.2 seconds. The two games also missed different scheduled decisions. The linked checks identify each crossing from consecutive decisions, accepted inputs, the charge change and the next room's board. The detailed date comparisons above retain the original pictures of the first registered crossing on each date. [September timings](september-keys.json) · [Recalculate both comparisons](keypresses.py)

The July pair issued the same 1,062 keys through the identical 3,577-point picture. The trial got there at 353.0 game seconds, 0.4 seconds before the selected player. Two matched staircase crossings account for that lead. Two other 0.2-second timing changes canceled each other out. The selected notebook missed frame 1,584 and the trial missed frame 2,740. At the first measured staircase they started from the same JPEG and reached the same floor-four board in 0.8 and 0.6 seconds respectively. [July keypresses](july-keys.json) · [Original July crossings](full-july.json)

![Lead in game seconds at each corresponding keypress up to the identical peak picture](time-to-peak.png)
