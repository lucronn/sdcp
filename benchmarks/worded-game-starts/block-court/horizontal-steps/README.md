# The sixth left press

I replayed every decision in the Tetris game that lost a row. The notebook kept choosing column 3 for the falling piece. At 48 seconds the game had acknowledged five left presses, and the picture showed only four columns of travel. The notebook pressed left again. The next picture showed the piece in column 3. Four pictures later it was in column 2.

[Watch the 18-second replay](sixth-press.mp4) · [Read the measured columns and original picture hashes](approach.json) · [Original game archive and receipts](../preview/first-trial/)

The column follows the piece’s left edge, counting from one. I replayed all 299 replies through the frozen notebook and checked its intended landing against the occupied squares in the original JPEGs. The replay holds three pictures so the extra press and the overshoot are visible. The game clock on the film gives their original times. [Independent check](audit.py) · [Film renderer](approach_film.py)

I registered two revised players to test whether waiting one decision for an acknowledged shift helps. One uses the current piece alone. The other also reads the next piece. [Test order and thresholds](registration.md) · [Follow the experiment](https://github.com/lucronn/sdcp/issues/98)
