# One correction in a fresh Magadeath round

SDCP clicked “Respawn in new arena” in the live browser on the VPS. It picked a patch on a striped crate, stepped right, and saw the patch shift 16 pixels left. **70 milliseconds** after receiving that picture, it pressed left. The crate settled **one pixel from its starting position**. The whole movement took **3.59 seconds** from the first reference picture to the settled reading. The last recorded game picture showed round one, 100 health and zero points. [Watch the seven-second replay](replay.mp4) · [Open the live VM](https://vps398.pomelohost.com/)

The controller read the crate at horizontal positions 128, 128, 112, 125 and 127 in a 250 × 160 game crop. The input service recorded 462 milliseconds on D and 393 on A. The public spectator independently showed the same five positions. Seven other pictured features could be followed through the step, and all seven ended within two pixels of their own starts. [Both sets of measurements](results.json)

The player used the same controller as the preceding arena. It chose the length of the left correction from the displacement it had just measured. This was a navigation trial. The public viewer delivered 106 frames over 17.57 seconds. The replay uses their original timing, trims the idle time and enlarges the tracked part of the crate. The white ticks mark its starting position. Captions report the last observation matched to the viewer. [Original game crops and physical input receipts](originals.tar.gz) · [Original spectator pictures](spectator.tar.xz) · [Previous arena](../right-and-forward/)

Run `python check.py` with Pillow and NumPy to remeasure both recordings. Run `python render.py` with FFmpeg installed to rebuild the annotated replay.
