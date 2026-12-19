# Do the July maze changes travel?

I froze the selected contestant and the July trial, then registered three practice dates one week after their tuning dates. Each notebook gets ten game minutes per date at the organizer's normal deadlines. The order alternates. I compare the highest score visible in the game and account for all 2,999 scheduled decisions. [Protocol published before play](protocol.json)

## April 24

The selected player reached **10,030** on floor 85. The July trial reached **7,008** on floor 73. Both got every scheduled turn. Their first 2,435 pictures and actions matched. At 8 minutes 7.2 seconds they saw the same picture with 14 charge and chose opposite directions. [Pictures, controls and scores](april.json)

The selected player went right, gained a nutrient 1.2 seconds later and reached the next floor with 12 charge. The July trial went left and reached the same floor with two charge. It ran out and restarted. The selected player stayed in its first attempt for the full ten minutes. [Selected player's original score picture](2026-04-24-selected/pictures/f8e1e6861f19ea0eac2b4a63e2d742d7ad553a587987ac3c54cd950e1a71342f.jpg) · [Trial's original score picture](2026-04-24-trial/pictures/cfb79e47a516364035ed9d0d1ce18a2b047f9bb8d5e2810c25352af78fa167ac.jpg)

Run `python check.py 2026-04-24` with Pillow and Polars to verify the pair. The checker re-reads the printed date and the walls from two neighboring opening frames in each game and checks the organizer receipts, actions and peak pictures. These points come from the practice game's HUD. The public gateway returned an unavailable score reading and wrote zero to its output.
