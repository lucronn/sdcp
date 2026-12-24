# Which disc colors need measuring again?

The released player resized the whole camera to a 600-pixel-wide image and measured the centers of all 42 squares every turn. The first revision compared each square’s RGB pixels with the preceding board. It reused the previous median only when every pixel in the sample matched. The control policy and move search still ran on every observation. [First source patch](reader.patch) · [Check changed pixels, mutable inputs and edge crops](test_disc_samples.py)

Across two original 30-second games, all **12,516 cell colors** and **298 controls** matched. During active play, the dashed board needed 149 new medians for 1,470 cell readings, and the canvas board needed 62 for 630. This reduced active-play CPU on Mac by 15% and 14% respectively. Across the full clock it saved 13% on the dashed board and 65% on the canvas. The dashed board missed the 20% requirement set before the comparison. Its victory animation kept changing the incoming JPEG. [Timing samples](mac-timing.json) · [Dashed-grid readings](development-cells.json) · [Canvas readings](transfer-cells.json) · [Registered test](registration.md)

Both versions won both fresh matches. They made all 149 decisions identically in each game. All 596 dashed-board pictures matched between the independent live runs. Three of 596 canvas pictures differed. Neither game missed an input. [Original live results](live-results.json)

The follow-up also resized just the measured board rectangle. It passed the active-play and full-round timing requirements on both Mac and Ubuntu. [Compare the two versions](board-region/) · [Watch the samples change](../../../media/practice-demos/changed-disc-samples/read-the-board.mp4)
