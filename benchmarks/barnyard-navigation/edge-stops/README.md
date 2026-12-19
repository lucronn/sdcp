# Trying the same stop in a second Magadeath arena

I respawned in Barnyard Brimstone and gave SDCP the same job as last time. Step sideways until the crate shifts 24 pixels, stop within three, then return. In the first run the crate reached 22. The texture tracker read 20 and pressed the key again. It finished 38 pixels from the start after 7.44 seconds. [Recorded run](replay.gif) · [Earlier successful round trip](../stop-on-a-mark/replay.gif)

![Original game pictures with the measured crate edge and goal marked](replay.gif)

I chose the crate and crop. SDCP sent the movement keys through the VM and used a fresh game picture for each correction. In a second run it read the crate edge directly. It reached 22 pixels again. With the keys released, the next picture measured 20, outside the tolerance. On a later rightward trial the first 300 ms keypress moved the edge 18 pixels by the time it settled. Six shorter presses added one pixel. The pictures measure the response. They do not distinguish a game collision from how the game sampled the keys. [Measurements for all six completed trials](results.json)

One additional trial lost the compositor geometry during calibration. Its partial pictures are in the archive. The VM released input. The earlier arena remains the verified round trip. [Original frames, control receipts and trial scripts](originals.tar.gz) · [Live VM desktop](https://vps398.pomelohost.com/)

Run `python check.py` with Pillow to measure the crate edge along six scanlines the live edge reader didn't use. Run `python figure.py` to rebuild the replay.
