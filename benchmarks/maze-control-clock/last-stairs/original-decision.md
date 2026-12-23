# One camera, two moves, 4.6 seconds left

The released maze player went left for a flower. The new player went right toward stairs three steps away. On this floor the flower was worth 74 points and advancing a floor with 122 nutrients was worth 122. Those values explain the choice. Only the released player's later score was recorded on this route.

![The original decision picture with arrows for the two replies and a white outline around the stairs](same-picture.png)

I gave each frozen player the original January camera pictures, the organizer’s remaining time and the receipt for its last move. The release reproduced all 2,999 controls. The new player matched the first 2,976. Its first different answer came at 9:55.4, on floor 74. I stopped its replay there because the remaining camera pictures follow the player that went left. [Both replies and the original JPEG identifier](fixed-camera.json) · [Replay program](replay_controls.py)

## What happened in live practice

The original completed the ten-minute game with a pictured best of 9,102. The first live run with the new player showed 8,470 when it hit the organizer’s wall limit at 9:46.35. It had already missed two decisions at 1:20.4 and 1:20.6. The new rule can first act at 9:55, so these runs cannot measure its effect on the score. In both cases the organizer returned no raw score and saved 0.0. A separate January pair was registered on a dedicated Mac. [First pair’s clocks, scores and receipts](local-january.json) · [Dedicated comparison](https://github.com/lucronn/sdcp/actions/runs/51235286257)

To recover the first live run, start with the [January reference archive](https://github.com/lucronn/sdcp/releases/download/headless-maze-clock/mac-stock-maze-cameras.tar.zst) and add the [new pictures and all five run receipts](https://github.com/lucronn/sdcp/releases/download/maze-finish-clock/january-new-pictures.tar.zst). Of its 2,293 distinct pictures, 2,245 already existed in the reference. The additional 48 pictures and receipts used 14.0 MB. Restore both with the commands below. [File counts and SHA-256](local-january-archive.json)

```sh
tar -xf mac-stock-maze-cameras.tar.zst
tar -xf january-new-pictures.tar.zst
python3 benchmarks/maze-control-clock/last-stairs/january_archive.py mac-maze january-trial
```
