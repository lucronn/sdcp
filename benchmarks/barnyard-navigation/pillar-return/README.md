# Finding the starting pillar again in Magadeath

I picked a brick pillar in the browser FPS and gave SDCP two marks. Step sideways until the pillar moves 16 screen pixels, then come back. I allowed three pixels either way. In the second arena SDCP moved it 13 pixels and stopped. Three right steps brought the edge back to **pixel 90**, exactly where it started. Four keypresses, 9.65 seconds. [Watch the recorded run](replay.gif) · [Live VM](https://vps398.pomelohost.com/)

![The pillar moves toward the green goal and returns to its starting pixel](replay.gif)

In the first arena the reader followed brickwork halfway down the picture. It reported a 14-pixel shift. The top of the tall pillar had moved **28 pixels**. A shorter pillar behind it had come into view. In the second arena I selected the upper edge of the central pillar, where the two outlines stayed apart. The successful run began with a 0.65-second left press. These were two different arenas. [Watch the overshoot](overshoot.gif)

Each step went through the VM’s Linux input device. SDCP used a fresh 250 × 160 crop before deciding whether to correct. The checker locates the pillar on seven other image rows using the blue channel. It confirms both stops in successive game pictures. The return measures the pillar’s position on screen. The input lease was free after the last observation. [Measurements](results.json) · [Original pictures, input receipts and trial scripts](originals.tar.gz)

The archive keeps the earlier attempts with too little measured movement and the first arena’s respawn screen, which interrupted a later attempt before its first key. With Python and Pillow installed, run `python check.py` to remeasure the original pictures or `python figure.py` to rebuild both replays.
