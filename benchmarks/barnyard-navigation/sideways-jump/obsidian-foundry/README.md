# A sideways jump in Obsidian Foundry

SDCP clicked Respawn in the desktop VM and entered Magadeath arena **210719**. It held Space for 86 milliseconds and D for 651 milliseconds. A tower corner moved 20 pixels left on screen and came back to its starting height after the jump. The spectator saw the same start and landing. The round ended with zero points. [Watch the 10-second replay](replay.mp4) · [Final scoreboard](score.jpg) · [Live VM](https://vps398.pomelohost.com/)

The corner stayed at (170, 24) in all 15 available stationary pictures. That recording stopped when its input lease expired. A fresh input session recorded the jump, both key releases and 17 requested crops. The corner reached 13 pixels below its starting row in those samples and landed at (150, 24). The separately recorded spectator measured 14 pixels at its peak and agreed to within one pixel in all 17 matched readings. Each recording uses its own clock. [Measurements](results.json) · [Guest crops and physical input receipts](originals.tar.gz) · [Spectator clip with timestamps](spectator.tar.xz) · [Stationary run error](idle-error.txt)

Run `python check.py` with Pillow and NumPy to remeasure the tower using the existing tower-cap reader and verify the order of the physical inputs.
