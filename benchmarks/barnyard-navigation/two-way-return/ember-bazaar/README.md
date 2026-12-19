# Two one-pixel returns in Ember Bazaar

SDCP clicked Respawn in Magadeath and tried the same job in both directions. It stepped left, watched a landmark shift **21 pixels** and pressed right twice. It finished **one pixel** from the starting mark in **4.94 seconds**. Stepping right shifted the mark **12 pixels**. One left correction brought it to within **one pixel** in **3.51 seconds**. [Watch the 24-second replay](replay.mp4)

The controller used the physical keyboard service and searched a 250 × 160 crop after each key release. Its first corrective key went down 70 ms after the left-step picture and 57 ms after the right-step picture. The independent public viewer matched all eleven measured positions. Its final frame showed round one in arena 672489, 100 health and zero points. [Original game crops and input receipts](originals.tar.gz) · [Spectator recording](spectator.tar.xz) · [Measurements](results.json)

Run `python check.py` with Pillow and NumPy to verify the receipt order, measure the landmarks again in the guest crops and locate them in the public recording. [Open the live VM](https://vps398.pomelohost.com/)
