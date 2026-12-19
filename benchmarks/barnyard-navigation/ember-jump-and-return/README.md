# A jump and a return in Ember Bazaar

SDCP respawned in Magadeath arena **480340**. After a sideways jump, it picked a stripe on a barrier, stepped right and tried to bring the stripe back to its starting place. The last frame of the movement recording showed 100 health. When I checked the live viewer three minutes later, the game had ended with **zero points**. [Watch the replay](replay.mp4) · [See the final score](outcome.jpg) · [Open the live VM](https://vps398.pomelohost.com/)

| Maneuver | What the game showed |
| --- | --- |
| First left step | The reader lost its landmark after pressing the key and stopped correcting. |
| Jump right | A tower corner went 17 pixels down the screen during the jump. It settled on its original row, 18 pixels left of its starting point. Three of 35 patches could be tracked from the idle check through landing. |
| Step right and return | The stripe moved 18 pixels. SDCP read the picture and pressed left 53 ms later. Five pixels remained after that correction. A second press brought the stripe within two pixels of its start. The full maneuver took 4.58 seconds. |

The jump used a preset pair of keys. The two corrections used fresh game pictures. The independent spectator agreed on the tower’s peak and landing. It also showed the stripe move 18 pixels from the second stationary reading and settle two pixels away. It placed the first stationary reading two pixels left of the guest’s. [All readings](results.json) · [Guest crops and physical input receipts](originals.tar.gz) · [Public spectator pictures and timestamps](spectator.tar.xz)

Run `python check.py` with NumPy and Pillow to remeasure the original pictures. Run `python render.py` with FFmpeg to rebuild the real-time replay and its magnified insets. The archive retains all 230 spectator deliveries over 39.5 seconds, including the first left step. [Checker](check.py) · [Replay renderer](render.py)
