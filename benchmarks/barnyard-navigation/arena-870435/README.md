# Two missed returns in Obsidian Foundry

I ran SDCP in Magadeath arena 870435. It tracked the stripes on a crate, stepped left and tried to put the crate back where it started on screen. It then tried the same thing to the right. [Watch the 40-second replay](replay.mp4) · [See the starting picture, first step and final picture for each attempt](readings.png)

| First step | Crate shift after the step | Distance from the start after six corrections | Time for the attempt |
| --- | ---: | ---: | ---: |
| Left | 10 px right | 18 px | 9.73 s |
| Right | 14 px left | 15 px | 9.16 s |

I set a four-pixel return target. Both attempts missed. In the left attempt one correction took the patch from pixel 126 past its target of 120 to 108. In the right attempt it went from 121 past its target of 127 to 143. The recording from the Mac matched the guest on all 20 readings. The player used a 250 × 160 game crop and physical A/D keypresses. The round ended with zero points and zero kills. [Final scoreboard](score.jpg) [Every reading and input sequence](results.json) · [Original guest crops and key receipts](originals.tar.gz) · [Public spectator recording with timestamps](spectator.tar.xz)

Run `python check.py` with NumPy and Pillow to verify the respawn click, ordered keypresses, pictures and independent spectator readings.
