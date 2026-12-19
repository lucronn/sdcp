# The mouse pointer stayed put. The crate moved.

In a fresh round of Barnyard Brimstone, SDCP stepped left and reported zero movement. Its reference patch included the stationary mouse pointer. Excluding a 24-pixel margin around the pointer and looking at the same three pictures gave **11 pixels of movement**. I measured the crate’s edge separately. It also moved 11 pixels. Both versions of the comparison used the same candidate patches. [Original game](https://magadeath.ai.studio/) · [Measurements](results.json)

![The crate’s left edge at the start, after the right strafe, and after the correction](crate-return.png)

In the next arena, the tracker chose a crate patch outside the pointer margin. It held right for **0.46 seconds**, saw its patch move **15 pixels**, then held left for **0.39 seconds**. The patch settled **one pixel** from its starting position. The crate’s left edge started at 106, moved to 90, and settled at 106. The reverse trial lost its patch after one left strafe and stopped. That time, the crate’s edge had moved 18 pixels. These trials used longer key holds and a longer wait for the new picture. The direct test of cursor exclusion is the first comparison on identical frames.

Two short tests of a higher crop saw too little displacement to correct. One attempt encountered the respawn screen before any keypress. The following respawn click lost its follow-up crop, so I checked the new playfield before resuming. I kept the original crops from all these attempts. This was a navigation test. [Original crops and physical input receipts](originals.tar.gz) · [VM measurement scripts](vm-scripts.tar.gz)

Run `python check.py` in this directory with Pillow installed to remeasure each reported position. The crate edge is measured in a separate strip of pixels below the successful controller’s reference patch. [Replay checker](check.py) · [Landmark matcher](../measure.py)
