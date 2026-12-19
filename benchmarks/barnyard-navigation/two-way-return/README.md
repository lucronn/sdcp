# Back to the same stripe in Magadeath

SDCP clicked Respawn, stepped right, and used a stripe on a barrier to find its way back. The stripe started at pixel **129**. After the first step it was at **113**. SDCP held left too long, saw the stripe pass its starting point, and reversed. It settled back at **129** in **6.85 seconds**. A left step took the stripe to **162**. Two corrections brought it back to **129** in **4.99 seconds**. [Watch the 25-second spectator replay](replay.mp4) · [Open the live VM](https://vps398.pomelohost.com/)

The movement keys went through the guest's physical input service. After each release the controller searched a fresh 250 × 160 crop for the same textured patch. The first pair of hands-off pictures shifted by six pixels during respawn. SDCP waited for a stable view before pressing a movement key. [Every measured position and input](results.json) · [Original pictures, controller and key receipts](originals.tar.gz)

I checked the recorded stripe positions again and measured separate patches outside the stripe. Nine were visible throughout each pass and moved with the outward step. Their median horizontal offset ended at zero on both returns. All nine finished within two pixels of their start after the right step, and eight did after the left. The last spectator picture showed round one, 100 health and zero points. [Recalculate from the archived game pictures](verify.py)

Run `python benchmarks/barnyard-navigation/two-way-return/verify.py` with Pillow and NumPy. The 136 public viewer frames span 25.25 seconds. The replay preserves their timing and shows the game area at 960 × 540.
