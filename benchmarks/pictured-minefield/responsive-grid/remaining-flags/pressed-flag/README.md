# The flag moved one pixel

The previous player opened all 80 safe squares and pressed the flag button. The changed bevel moved its detected center from (48, 635) to (48, 636). Of 137 red pixels seen across the two pictures, 134 occupied the same coordinates. The player waited for the rest of the game. [Original button pictures](pressed-button.png) · [Paired result](../counted-endgame/mac-game.json)

The new reader checks the accepted press, both bevels, the unchanged board and the overlap of the flag itself. If those agree across the two observations it accepts a one-pixel shift and remembers the pressed position. Every following mark still needs its own receipt and visible flag. On the archived game the first new reply was a square click at 32.2 seconds. All 625 packaged tests passed with the six native helpers. [Comparison notebook](builds.json) · [First-run criteria](registration.md) · [Source change](reader.patch)
