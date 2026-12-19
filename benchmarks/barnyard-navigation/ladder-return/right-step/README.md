# One right step and one correction in Magadeath

SDCP clicked Respawn, stepped right and found the same ladder again in Barnyard Brimstone. It used the yellow rungs to decide how long to hold the left key. I checked the two grey rails separately. Both moved nine pixels, came within one pixel after the correction, and settled exactly where they started. The round trip took **5.52 seconds**. [Watch the 24-second spectator replay](replay.mp4) · [Live VM](https://vps398.pomelohost.com/)

The original VM crops show the rails at 87 and 93, then 78 and 84, then 86 and 92, then 87 and 93. The right key was held for 920 ms and the left for 520 ms. The controller was identical to the one used for the earlier leftward starts. The new arena needed one correction. [Controls, source pictures and scripts](originals.tar.gz) · [Earlier leftward start](../second-arena/)

SDCP then pressed Space for 86 ms. A stripe on the foreground crate moved down 28 pixels and returned to its starting row by 4.42 seconds. The HUD shows zero points during this movement test. [Measurements](results.json)

The public viewer delivered 191 frames in 31.72 seconds. Its own pictures show both rails and the crate stripe reaching the same measured positions as the VM crops. The replay uses consecutive viewer frames at their original timing. The green box shows the part magnified on the right. The controller received bounded compositor crops and physical input receipts. The spectator recording ran separately on the Mac. [Original game-area viewer frames and timestamps](spectator.tar.xz)

Run `python verify.py` with Pillow to remeasure both sources. Run `python render.py` with FFmpeg to rebuild the MP4. The viewer archive contains the game area from the public JPEGs, cropped with jpegtran. [Checker](verify.py) · [Renderer](render.py) · [Public viewer recorder](record.mjs)
