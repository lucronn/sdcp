# Three jumps in Barnyard Brimstone

I gave SDCP a simple test in the browser FPS. Press Space, watch a nearby crate and a distant brick wall, then check whether they come back to their starting positions. On the third jump, the crate moved down **55 pixels** and the wall moved down **15**. Both were back at their starting rows by **4.4 seconds** on the VM clock. [Play the game](https://magadeath.ai.studio/) · [Live VM](https://vps398.pomelohost.com/)

![The recorded jump, with elapsed time and the movement of the crate and wall](jump.gif)

The player gave three short presses of the physical Space key through SDCP’s Linux input device. The largest observed crate shifts were 37, 55 and 55 pixels. Two hands-off trials measured zero movement at both landmarks. The first two jump recordings ended at 3.2 seconds while the view was still descending. The third continued for 5.6 seconds. The replay holds each requested game crop until the next recorded sample. The side marks show the starting rows.

In the previous arena, a 0.46-second right strafe shifted the upper wall edge 11 pixels left. A snowman passed in front of the tracked patch, and the controller stopped. Two mouse movements of +24 and −24 counts moved the pointer out and back. The same wall edge stayed at pixel 182 across all four observations. Camera turning remains unverified in that session.

The archive includes the earlier stationary-floor and roof attempts, the respawn checks, the physical input receipts and the original crops. With Python and Pillow installed, run `python check.py` here to measure the wall edge and independently check every recorded crate and brick height. [Results](results.json) · [Checker](check.py) · [Original frames, receipts and VM trial scripts](originals.tar.gz)
