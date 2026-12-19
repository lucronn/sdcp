# The same controller in a second Magadeath arena

I respawned in Barnyard Brimstone and ran the same ladder controller in a different arena. One left step shifted a distant ladder rail 10 pixels and the nearby pillar 21. After one right step those offsets were five and eleven. After the second, both were zero. I checked again with the keys released. The round trip took 7.60 seconds on the VM clock. [Watch the 10-second replay](replay.mp4) · [First arena](../)

The player steered from the yellow ladder rungs. Its last reading was half a pixel from its start. I checked the gray rails and the pillar edge separately in the original crops. The pillar played no part in choosing any of the three keys. Its left edge went from 117 to 138, then 128, then 117. These are positions in the game picture. [Measurements and keypresses](results.json)

In the same live round, an 88 ms Space press moved the near wall down 11 pixels before it returned. With the keyboard idle the wall stayed on row 104 in all 17 pictures. The input receipts place the respawn click before both observations and the ladder run.

Run `python verify.py` with Pillow to remeasure the pictures and check the input order. It also compares the controller byte for byte with the one used in the first arena. Run `python render.py` with Pillow and FFmpeg to rebuild the replay. It holds each original observation until the next one was captured. [Original VM observations and scripts](originals.tar.gz) · [Verification code](verify.py)
