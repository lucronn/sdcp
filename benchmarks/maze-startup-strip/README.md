# Reading the maze while the title clears

On the Mac, the selected player used **154 ms of CPU** to reach its first playable July move. The trial used **80 ms**. In September it went from **133 to 70 ms**. These are medians from five alternating pairs of replays. Both players returned the original controls on all 24 recorded decisions on each date, including eight decisions after the first down arrow. [Measured openings](mac-result.json) · [Original game pictures](opening-pictures.tar.gz)

![Two July game pictures with the score strip outlined, and CPU time through the first playable arrow](opening.png)

The previous Linux timing run lost frame 16 after a 153 ms decision on frame 12. The maze was still opening. Space had been acknowledged and the retry was two seconds away from the original keypress. During that interval, the trial reads only the top 40 rows with the existing JPEG decoder and HUD reader. If it finds no counters, it can return the ordinary skip. A valid HUD, a missing acknowledgement, an unsupported picture or a due retry calls the full reader. On both dates it handled the original retry on frame 44 and the original first arrow on frame 64. The older Linux player's 153 ms spike did not recur in these Mac replays. [Historical Linux clocks](../maze-flower-rescue/scheduler) · [Participant patch](startup.patch) · [Registered thresholds](https://github.com/lucronn/sdcp/issues/22#issuecomment-7861674860)

## Five paired Linux replays

On the VM the July opening took 279 ms of CPU through the first arrow in the selected notebook and 163 ms in the trial. September fell from 246 to 131 ms. The trial preserved every checked decision across all five pairs. The first July arrow itself took 20.45 ms compared with 18.14 ms, a 12.7% increase against the registered 10% limit. The notebook therefore missed its Linux replay qualification. [Inspect both dates](linux-result.json) · [Download the paired input and timing receipts](linux-pairs.json.gz)

## Ordinary Mac games

In a fresh pair of 30-second July games, both players sent the first arrow at 3.2 game seconds and scored 20. The selected player used 131 ms of CPU through that arrow and the trial used 75 ms. Their first 31 game pictures and replies matched. The selected game missed frame 128. The trial received all 149 decisions. Both fresh openings matched all 24 pictures and controls used in the July replay. A separate long practice was active on this Mac during the pair. [July game receipts and both score pictures](mac-july.json)

The fresh September games produced all **149 identical pictures and 149 identical replies**. Both scored 36. Through the first arrow, the selected player used 120.7 ms of CPU and the trial used 75.5 ms. Each run matched all 24 opening pictures and moves in the September replay. [September receipts and scored HUD](mac-september.json)

## Verification

The Mac passed eight targeted cases and 76 existing maze and dungeon tests with all six notebook helpers compiled. The 48 distinct JPEGs supplied the same top 40 rows as a full decode, byte for byte. The live Linux qualification follows the earlier ten-minute July practice on the same VM. [Native cases](cases.py) · [Notebook identities](identity.json) · [Ordered Linux/KVM phase receipts](foundation.json)

Run `python check.py mac-pairs.json.gz` here to check all paired controls, acknowledgements and CPU measurements. Run `python live.py mac july` to verify the new games, including the original displayed score and official Parquet row. The participant rebuilds from the pinned selected notebook with the [shared notebook builder](../racing-reserve/build.py), this folder as `--evidence`, and `--patch startup.patch`. Build the native helpers with the [extraction script](../maze-exact-reuse/selected-notebook/extract_runtime.py). The replay takes a host label, both native directories, the organizer SDK directory, the [recorded opening fields](../maze-exact-reuse/selected-notebook/opening-fields.json), and an output gzip file.

## Ordinary Linux games

Both Linux players sent their first arrow at 3.2 game seconds. July’s CPU time through that arrow fell from 289 to 172 ms. Both scored 20. The trial missed one of the 149 decisions later, at 26.2 game seconds. The selected notebook delivered all 149. September fell from 297 to 169 ms, with all 149 pictures and actions identical and a score of 36 for both. [Compare all four dated pairs](live-opening.png) · [July originals and receipts](linux-july.json) · [September originals and receipts](linux-september.json)

The missed July turn came after the 130th identical picture and control. Both agents pressed up at 26 seconds. The trial’s reply took 156.1 ms against a 150 ms handoff budget. The selected reply took 121.7 ms. Of the extra 34.4 ms, 4.3 ms was additional handler-thread CPU and 29.2 ms was extra elapsed time inside the handler outside that measured CPU time. The clocks do not distinguish scheduler waits from blocking or work on other threads. [Reconcile both original timing ledgers](linux-late-turn.json)

## Four-game Mac circuit

The trial delivered all 596 scheduled decisions across the four ordinary 30-second games, with zero refused, dropped or replaced actions. The game pictures showed 169 racing points, 20 maze points, at least 29 seconds in Cavebots battle and 540 space-game dollars. All four organizer Parquet rows were 0.0. [Verified circuit](mac-four-result.json) · [Original pictures, controls and Parquet](mac-circuit)

## Four-game Linux circuit

The trial delivered 546 of 596 scheduled decisions. Racing delivered 149, the maze 148, Cavebots 137 and the space game 112. The pictures and control ledgers showed 169 racing points, 20 maze points, at least 23.6 seconds in battle and 450 space-game dollars. The trial missed the Linux delivery threshold, as well as the registered CPU threshold for its first July arrow. The selected notebook stays in use. [Four-game comparison](linux-four-result.json) · [Original Linux pictures, controls and organizer output](linux-circuit)
