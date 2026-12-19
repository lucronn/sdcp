# Stopping on a mark in Barnyard Brimstone

I gave SDCP two stops in the browser FPS. Step sideways until the crate moves **24 pixels** across the screen, then return to the start. The crate went **38 pixels**. SDCP reversed, settled at **21**, and got back to **2 pixels** from the starting line. Five keypresses, **6.23 seconds**. [Play Barnyard Brimstone](https://magadeath.ai.studio/) · [Watch the VM desktop](https://vps398.pomelohost.com/)

![Recorded game pictures with the requested and measured positions marked under the crate](replay.gif)

I selected a crop containing the crate. SDCP tracked a textured patch, measured what its first step did, and chose each subsequent key and hold time from a fresh game picture. At each stop it waited for a second picture with the keys released. Timing starts at the second baseline picture. I checked the crate face on 11 scanlines in the original images. On two earlier passes in this round the first step moved that edge 18 pixels in either direction. Both passes brought it back to the exact starting pixel. [Measurements](results.json) · [Original crops, input receipts and VM scripts](originals.tar.gz)

Run `python check.py` with Pillow installed to remeasure the three runs. Run `python figure.py` to rebuild the replay.
