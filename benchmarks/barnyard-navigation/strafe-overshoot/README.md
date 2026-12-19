# Catching a sideways overshoot in Barnyard Brimstone

I gave SDCP the same job twice in the browser FPS. Step sideways and use a striped crate to find the starting view again. Each first keypress lasted 0.46 seconds. The crate moved **16 pixels** on the rightward step and **34 pixels** on the leftward step. [Recorded replay](replay.gif) · [Play Barnyard Brimstone](https://magadeath.ai.studio/)

The rightward trial took one correction and settled in **3.56 seconds**. In the leftward trial, SDCP crossed its starting line and saw the crate on the other side. It reversed the key. That run took five corrections and settled in **8.36 seconds**. The crate edge finished at pixel **52** both times. It started at **53**. Times run from the first observation to the final hands-off observation on the VM.

![Both strafes with the crate edge measured after each key release](replay.gif)

SDCP tracked a textured patch in a 250 × 160 crop and sent the movement keys through the VM’s Linux input device. I checked its measurement against the outside edge of the crate on 14 scanlines. The pointer stayed outside the crop. The replay holds each original frame until the next observation. These two navigation trials ended after the final key release. [Measurements](results.json) · [Original crops, input receipts and controller](originals.tar.gz) · [Live VM desktop](https://vps398.pomelohost.com/)

Run `python check.py` with Pillow installed to check the original frame and input order and measure the edge independently. Run `python figure.py` to rebuild the replay.
