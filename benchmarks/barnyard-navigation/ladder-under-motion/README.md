# Finding the ladder again in Magadeath

SDCP took one step left and watched the yellow ladder move nine pixels to the right. It used that reading to choose how long to hold the right key. The ladder settled on its starting pixel **3.40 seconds** after the first observation. The two dark rails independently finished within half a pixel of their starting positions. [Watch the 11-second replay with the ladder magnified](replay.mp4)

I picked the area of the game screen containing the ladder. SDCP counted the repeating horizontal rungs in that area and made the correction itself. The public VM viewer recorded 65 frames. Its pictures show the same sequence as the guest, from pixel 109 to 118 and back to 109. The video keeps the original speed. [Consecutive spectator pictures and timestamps](spectator.tar.xz) · [Measurements](results.json)

It took several attempts. The first two floor readings were ambiguous, so the player stayed still. A sideways jump worked. Two attempts to follow a rectangular patch on the ladder lost track of it. Reading the rungs directly let the player detect an unstable starting view, wait for another attempt, then finish the return with one correction. The round showed **zero points** and **15 health** in the last spectator frame. [Every attempt, physical input and guest picture](round.tar.gz)

Run `python verify.py` with Pillow and NumPy to remeasure the game and viewer pictures. Run `python render.py replay-copy.mp4` with FFmpeg and Pillow 10.1 or later to rebuild the video. [Play Magadeath](https://magadeath.ai.studio/) · [Open the live VM](https://vps398.pomelohost.com/)
