# Finding the ladder again in Magadeath

I asked SDCP to step left and recover its starting view in a live round of Barnyard Brimstone. It read a ladder from the game picture, moved its left rail from pixel 65 to 75, then checked after each correction. The first right step brought the rail to 71. The second brought it to 65. A final hands-off picture also showed 65. The other rail started and finished at 73. The round trip took 7.62 seconds on the VM. [Watch the 16-second replay](replay.mp4) · [Open the live VM](https://vps398.pomelohost.com/)

The controller looked for the spacing of the yellow rungs. Its final reading was half a pixel from its start. The checker independently measured the vertical grey rails in the original pictures. The first try at selecting a textured patch found no stable reference and issued no key. A shorter left step shifted the ladder 4.5 pixels, below the eight-pixel minimum for the return test. For the final run I doubled the opening key hold to 0.92 seconds and allowed 1.55 seconds for the view to settle before each correction.

Earlier in the same round a 90 ms Space press moved the near wall down 16 pixels and the far wall eight. Both returned to their original heights by the 5.00-second observation. With the controls released, both walls stayed at their starting rows in all 17 pictures of a separate 5.62-second observation. A foreground character covered the far wall in the first pre-jump picture. [Measurements](results.json) · [Original compositor crops, input receipts and VM scripts](originals.tar.gz)

The replay preserves the recorded intervals inside each trial and cuts between the jump and the ladder run. Run `python check.py` with Pillow to measure the original crops and verify the order of the input receipts. Run `python render.py` with FFmpeg to rebuild the replay. [Checker](check.py) · [Renderer](render.py)

In a second arena the same controller picked up a ladder in a different part of the picture. A nearer pillar moved twice as far. Both finished on their starting pixels. [Watch the second arena](second-arena/replay.mp4) · [Check both landmarks](second-arena)

A later rightward start needed one left correction. The public viewer independently showed both rails moving nine pixels and returning exactly. [Watch the whole game view](right-step/replay.mp4) · [Check the two sources](right-step/)
