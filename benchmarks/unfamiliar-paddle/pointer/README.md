# Breakout with mouse controls

With the same mouse instructions and opening pictures, the installed player stayed still for all 149 turns. It lost a life at 20.65 seconds. The first pointer controller moved eight times, returned that ball at 20.60 seconds and cleared the board at 26.80 seconds. It kept both starting lives until the board reset. [Watch the nine-second comparison](replay.mp4) · [Read the original mouse runs](mac/) · [Registered test](https://github.com/lucronn/sdcp/issues/52)

The contestant reads the paddle and incoming ball from two pictures, measures their displacement and projects the ball to the edge of the visible court. For a documented mouse-controlled paddle it maps the projected landing position into the game's viewport. The organizer accepted all 149 replies in both Mac runs. [Controller change](paddle.patch) · [Notebook hashes](identity.json) · [Picture referee and control checks](measure.py)

The external game is the original Breakout HTML from the earlier paddle test. The practice registry changes its control description to an input the game already supports. The organizer's gateway and the game code are unchanged. Both notebooks received anonymous game pictures and legal controls. The life and brick reader runs separately after the game. [Practice registry](prepare.py) · [Original game revision and controls](../protocol.json)

Use the organizer's Python dependencies and Pillow, NumPy and Polars. From this directory, run `python measure.py mac mouse` to reproduce the readings, and `python replay.py mac/baseline-mouse.tar.xz mac/trial-mouse.tar.xz replay.mp4` to rebuild the clip with FFmpeg. The full logs and keyboard checks are tracked in the [issue](https://github.com/lucronn/sdcp/issues/52).
