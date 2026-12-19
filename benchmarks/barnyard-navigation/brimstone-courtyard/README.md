# A one-pixel return in Brimstone Courtyard

I ran SDCP in a fresh Magadeath arena, number 430136. On the first step to the right, it lost its landmark and released the controls. On the next attempt it stepped left, watched the crate shift, and pressed right 80 milliseconds after the new picture arrived. The edge of the crate went from pixel 15 to 31 and settled at 16. The maneuver took 3.55 seconds. [Watch the 30-second round](replay.mp4) · [See the crate move](crate.png)

The public spectator and the guest independently show the crate edge at 15, 15, 31, 18 and 16 across the five readings. The controller followed a textured patch above that edge. It used a 250 × 160 crop to choose the correction. The two forward keypresses after the return were preset. The round later ended with **zero points and zero kills**. [Final scoreboard](score.jpg) [Measurements](results.json) · [Game crops and input receipts](originals.tar.gz) · [169 public viewer frames](spectator.tar.xz)

Run `python check.py` with NumPy and Pillow to remeasure the return. Run `python figure.py` to rebuild the comparison from the original public frames. The movement is visible around 9–12 seconds into the spectator replay. [Open the live VM](https://vps398.pomelohost.com/) · [Play Magadeath](https://magadeath.ai.studio/)
