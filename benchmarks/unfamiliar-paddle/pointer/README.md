# Breakout with mouse controls

With the same mouse instructions and opening pictures, the installed player stayed still for all 149 turns. It lost a life at 20.65 seconds. The first pointer controller moved eight times, returned that ball at 20.60 seconds and cleared the board at 26.80 seconds. It kept both starting lives until the board reset. [Watch the nine-second comparison](replay.mp4) · [Read the original mouse runs](mac/) · [Registered test](https://github.com/lucronn/sdcp/issues/52)

The contestant reads the paddle and incoming ball from two pictures, measures their displacement and projects the ball to the edge of the visible court. For a documented mouse-controlled paddle it maps the projected landing position into the game's viewport. The organizer accepted all 149 replies in both Mac runs. [Controller change](paddle.patch) · [Notebook hashes](identity.json) · [Picture referee and control checks](measure.py)

The external game is the original Breakout HTML from the earlier paddle test. The practice registry changes its control description to an input the game already supports. The organizer's gateway and the game code are unchanged. Both notebooks received anonymous game pictures and legal controls. The life and brick reader runs separately after the game. [Practice registry](prepare.py) · [Original game revision and controls](../protocol.json)

Use the organizer's Python dependencies and Pillow, NumPy and Polars. From this directory, run `python measure.py mac mouse` to reproduce the readings, and `python replay.py mac/baseline-mouse.tar.xz mac/trial-mouse.tar.xz replay.mp4` to rebuild the clip with FFmpeg. The full logs and keyboard checks are tracked in the [issue](https://github.com/lucronn/sdcp/issues/52).

## Repeating the game on Linux

At 14.00 seconds the player requested x = 505. The paddle reached that position at 14.25 and stayed there until the ball returned at 20.60. That gave it **6.35 seconds to spare** on both hosts. There were five distinct destinations among the eight mouse moves. [Watch the paddle move and the ball arrive](positioning.mp4) · [Mac pictures and coordinates](mac-placement.json) · [Linux pictures and coordinates](linux-placement.json) · [Reproduce the reading](placement.py)

The first Linux runs reproduced the miss at 20.65 seconds and the return at 20.60. The new player cleared the board at 26.80 seconds. The Mac numeral templates could read none of the Linux counters. I transcribed three visible Linux numerals and kept the same crop and recognition thresholds. The resulting reader recognized the lives in all 596 pictures from each run. The ball and brick readers worked unchanged. [Three Linux counters](linux-lives.png) · [Original Linux recordings](linux/) · [Reproduce with `python measure.py linux mouse --host linux`](measure.py)

On the two original arrow-key games, the first Mac trial reproduced the installed player's 298 controls and 1,192 pictures exactly. A follow-up tightened the language check. “Move the mouse to launch a ball from the bottom paddle” should leave the paddle controller idle. The second notebook requires instructions that connect pointer motion with paddle positioning. [First keyboard comparison](mac.json) · [Control cases](test_pointer.py) · [Second notebook and patch](qualified/)

To reproduce either notebook, pass the installed parent and a new output filename to `python build.py`. Add `--patch-folder qualified` for the stricter build. The builder checks the parent, module and output hashes. [Rebuild script](build.py)

I installed the stricter notebook on Mac and Linux after both hosts matched the previous release in all four public practice games. Fresh games through both installed links cleared the board at 26.80 seconds. A follow-up player used **five mouse moves instead of eight** and produced exactly the same 596 pictures on each host. [Installed build and fresh games](qualified/) · [Five-move follow-up](acknowledged/)
