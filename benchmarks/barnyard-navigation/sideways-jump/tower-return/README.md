# Returning to a tower after a sideways jump

SDCP pressed the visible respawn button and entered a fresh Magadeath round in the VPS desktop. It jumped right, watched one pale ledge on the tower, and tried to bring that ledge back to its starting column. The two-pixel return target was set in the controller before the first correction. [Watch the 23-second replay](replay.mp4) · [Live desktop](https://vps398.pomelohost.com/)

| Observation | Horizontal pixel | Vertical pixel |
| --- | ---: | ---: |
| Before the jump | 213 | 24 |
| After landing | 194 | 24 |
| After the first left step | 200 | 24 |
| After the second left step | 207 | 24 |
| After the third and fourth left steps | 207 | 24 |

The guest input service recorded Space down for 87 ms and D down for 672 ms. At its highest sampled displacement, the ledge moved 13 pixels vertically. It held its landing position in all 17 subsequent hands-off samples. The controller made four left corrections and stopped six pixels short of the original column. The round ended with zero points and zero kills. [Final scoreboard](score.png) · [Controller](return_to_tower.py)

The player used a requested 248 × 240 pixel crop and the guest’s physical input service. A separate recorder captured the public spectator. An independent reader located the same corner to within one pixel on all 17 jump samples and five correction samples. Some consecutive samples showed the same game picture. The replay joins two excerpts at their recorded speed and enlarges the area read by SDCP. [Guest crops and input receipts](guest.tar.gz) · [Jump spectator](sideways-viewer.tar.xz) · [Return spectator](return-viewer.tar.xz)

Run `python check.py` with Pillow and NumPy to reproduce the [measurements](results.json). Run `python render.py` with FFmpeg installed to regenerate the video. The published correction receipts omit the expired input lease identifier.
