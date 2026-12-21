# Keeping one battery in reach

On floor 25 the maze player had seven charge. Both moves gave the three pictured flowers the same catch estimates. The original player went down and lost its last route to a battery. The revision went left. The routes met again 0.8 seconds later. Both players ran out of charge at **2:49.4** on the same game frame. [Watch both original games](two-routes.mp4) · [Open the decision](october.mp4#t=166.4)

Both players finished with **700 points**. The trial missed its registered October target. I kept the installed notebook. The October trial answered all 2,999 scheduled turns. [Full trial at the high score](october.mp4#t=166) · [Original control camera](october-control.mp4) · [Original game results](october-result.json) · [Registered selection criteria](registration.md) · [Experiment record](https://github.com/lucronn/sdcp/issues/87)

At **2:46.6** the original and revised games had shown the same first 832 pictures and controls. The two full maze clocks used the October 3 board. A new 190-second control camera reproduced the first 949 pictures and controls of the ten-minute parent. The public kit saved its usual null gateway score and a zero in its Parquet file. The numbers above come from the game's visible counters.

[Original decision picture](same-room.jpg) · [Trial score picture](october-best.jpg) · [Complete comparison](october-result.json) · [Registered thresholds](registration.md)

## Reproduce the check

From this directory, install NumPy, Pillow and Polars in Python 3.12 or newer. The film checks use FFmpeg and ffprobe. Both local source builds passed 492 tests and produced notebook `7d51107a489badda03e4ef70a8d0b17fb4ba5bce0fbd2e2ba4e0b5f021d9a863`. [Source identities](identity.json) · [Release build tests](rebuilt-suite.txt)

```sh
mkdir refill-source
tar -xzf practice-source.tar.gz -C refill-source
python refill-source/build_submission.py refill.ipynb
python verify_october.py --source refill-source
```

To replay the frozen policy on seven archived histories, provide the extracted public organizer kit containing `games.json` and `gga/`. Run `python verify_archives.py --source refill-source --sdk /path/to/official` from here. October changed on turn 833 and December 11 on turn 559. The other five boards retained all 14,995 recorded turns. [Archived comparisons](archives.json)
