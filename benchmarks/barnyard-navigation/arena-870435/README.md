# Two missed returns in Obsidian Foundry

I ran SDCP in Magadeath arena 870435. It tracked the stripes on a crate, stepped left and tried to put the crate back where it started on screen. It then tried the same thing to the right. [Watch the 40-second replay](replay.mp4) · [See the starting picture, first step and final picture for each attempt](readings.png)

| First step | Crate shift after the step | Distance from the start after six corrections | Time for the attempt |
| --- | ---: | ---: | ---: |
| Left | 10 px right | 18 px | 9.73 s |
| Right | 14 px left | 15 px | 9.16 s |

Both attempts passed through the four-pixel target before SDCP stopped. The spectator saw the crate one pixel from its starting mark after the left step and three pixels away after the right. SDCP took its own readings on either side of those moments and kept correcting. The last readings were 18 and 15 pixels off. [Every spectator position between the readings](stop-windows.json)

![The crate at its starting mark, the closest return and the final position on each attempt](stop-windows.png)

I scored each attempt at its final position. Both missed. In the left attempt one correction took the patch from pixel 126 past its target of 120 to 108. In the right attempt it went from 121 past its target of 127 to 143. The recording from the Mac matched the guest on all 20 readings. The player used a 250 × 160 game crop and physical A/D keypresses. The round ended with zero points and zero kills. [Final scoreboard](score.jpg) [Every reading and input sequence](results.json) · [Original guest crops and key receipts](originals.tar.gz) · [Public spectator recording with timestamps](spectator.tar.xz)

Run `python check.py` with NumPy and Pillow to verify the respawn click, ordered keypresses, pictures and independent spectator readings.

Run `python stop_windows.py` to remeasure every spectator delivery from the first completed step through the final reading. It checks each in-range position with two shifted crops of the stripe. Several deliveries show the same picture. Run `python show_stops.py` to recreate the comparison above.
