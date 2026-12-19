# One pixel from the starting point in a fresh Magadeath arena

SDCP clicked **Respawn in new arena**. One left step moved a patch on the crate from pixel 128 to 162. SDCP pressed right, read 150, pressed right again and read 131. It released the keys and the patch settled at **129**. The return took **4.86 seconds**. A second recording from the public VM viewer showed the same six positions as the player. [Watch the 18-second replay](replay.mp4) · [Open the live VM](https://vps398.pomelohost.com/)

The controller chose its reference patch inside a 250 × 160 crop, then chose the direction and length of each correction from a fresh reading. Four other patches tracked the sideways step. Three ended within two pixels of their starting points. The player first checked the respawn button against an old picture and withheld the click. I checked the button's current hover appearance before letting it retry. [Original compositor crops, scripts and physical input receipts](fresh-round.tar.gz)

It then performed a scripted sideways jump, holding D for 651 milliseconds and Space for 86. Of 35 separate patches tested, three could be followed out, up and back to within one pixel of their starting height at landing. The final game display showed round 1, 100 health and zero points. [Measurements](results.json)

Run `python check_round.py` with Pillow and NumPy. The checker locates each control observation again in the independent spectator recording, then remeasures the patch in those pictures. Recording time and controller time each come from their own clock. [105 timed spectator pictures cropped to the game](spectator.tar.xz)
