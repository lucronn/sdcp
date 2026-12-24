# Count the colored pixels the player needs

The first revision saved 19.68%, 20.20% and 12.64% of full decision CPU in the three paired Mac replays. It passed every pixel and decision check. March missed the 15% timing threshold. [Earlier timing samples](mask-only-mac-timing.json) · [Earlier optical checks](mask-only-mac-boards.json)

The next revision will count near-frog and outside-background pixels in the same traversal of each lane. The goal row still needs the whole shape to distinguish a landed frog. Preserve the per-pixel comparison there. On other rows compare every column count, then the complete board and original decision. Keep the same four alternating timing pairs, 15% minimum CPU saving and 5% p95 limit on each recorded course. Compare against the original selected release in all three games. Keep any failures.
