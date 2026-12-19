# One jump past two walls in Magadeath

SDCP clicked **Respawn in new arena** and pressed Space for 89 milliseconds. The top of the near brick wall moved down 29 screen pixels. The back wall moved down 17. Both returned to their original rows in the last observation, 5.62 seconds after the press on the VM clock. [Watch the recorded jump](jump.gif) · [Live VM](https://vps398.pomelohost.com/)

![A single Space press and two measured wall heights](jump.gif)

I kept the controls idle for a second 5.61-second observation. The near wall stayed on row 99 in all 17 pictures. A character stood in front of the back wall. The checker could read that edge in zero of the 17 idle pictures.

Each observation is a 248 × 240 compositor crop. The checker looks for a horizontal masonry edge across 20 columns on the near wall and 32 on the back wall. Each column must agree to within one pixel. The recording preserves the original time between pictures. The original jump and idle runs both released the desktop input device. [Measurements](results.json) · [Original pictures, input receipts and observation script](originals.tar.gz) · [Recheck the measurements](check.py)

The [entry receipt and original before-and-after pictures](entry.tar.gz) record the OS click on the visible yellow respawn button. Their compositor frame numbers and monotonic times precede the first jump observation.
