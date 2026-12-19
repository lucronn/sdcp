# One correction, then a step toward the barrier

SDCP respawned in Sulphur Citadel, Magadeath arena 144286. A flash crossed its first view. When the landmark disappeared from the next picture, it left the keys alone. Once it had two stable readings, it stepped right. A feature on the crate shifted 16 pixels. One left correction brought it back to within one pixel of its start in **3.60 seconds**. The last recorded game frame showed 100 health and zero points. [Watch the 30-second round](replay.mp4)

The player chose the length of the left correction from the observed displacement. It then held W for **422 milliseconds**. The front face of the striped barrier went from 209 pixels wide to 213 just after release, then settled at 216. The public viewer independently showed the same widths and all five positions during the sideways return. Its 174 frames missed the first flash seen by the player. [Every measured position](results.json) · [Previous left-first round](../)

Run `python check.py` with NumPy and Pillow. The check uses a separate patch tracker on the game crops, measures the barrier across nine rows and finds the corresponding pictures in the timed viewer recording. It also compares both controller scripts byte for byte with the previous trial. [Original VM pictures, input receipts and scripts](originals.tar.gz) · [Public viewer pictures](spectator.tar.xz)
