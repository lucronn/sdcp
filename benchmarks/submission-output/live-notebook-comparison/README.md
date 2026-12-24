# Two released notebooks on one live game

`practice_notebook.py --compare-notebook SECOND.ipynb` starts a second notebook server alongside the driver. It forwards the original organizer request, including the current and recent camera pictures, time, held controls and the last input acknowledgment. Only the driving notebook's reply reaches the game. Both notebooks keep their own memory.

On the Mac the two separate maze commands took **99.1 seconds** together. Checking the two players in one game took **57.4 seconds**. All 149 camera images, decisions and acknowledgment outcomes agreed with both independent games. All three games rendered 600 frames. Timing includes notebook startup, the browser and teardown. [Mac measurements](mac-maze-comparison.json) · [Registered comparison](registration.md)

In a separate four-in-a-row game, the current player chose the center column at **0.2 seconds**. A player released before board support chose to wait. The same two answers appeared in independent runs. The shared run kept the first differing picture, stopped the comparison, and the driver completed the remaining 73 decisions. The older player's subsequent moves and score require its own game. [Watch the 16-second recording](../../../media/practice-demos/live-notebook-comparison/comparison.mp4) · [Mac board measurements](mac-board-comparison.json)

On a fresh Ubuntu runner, the two separate commands took **168.1 seconds** together. The shared run took **84.5 seconds**. It passed the same 149-turn and 600-frame checks. Both hosts passed on the first attempt. [Ubuntu measurements](ubuntu-maze-comparison.json) · [Hosted reproduction](https://github.com/lucronn/sdcp/actions/runs/51547158120)

## Use the comparison

Extract the [pictured-disc-endgames practice source](https://github.com/lucronn/sdcp/releases/download/pictured-disc-endgames/practice-source.tar.gz) or the [original measured release](https://github.com/lucronn/sdcp/releases/download/pictured-hop-player/practice-source.tar.gz). Both contain the same verified practice entry point. Install the normal practice dependencies, supply the public organizer kit, and apply the practice-only change using this directory's installer. Run from the source directory with a fresh output path.

```sh
python /path/to/live-notebook-comparison/install.py .
python practice_notebook.py current.ipynb output --official /path/to/kit \
  --games blarglike --minutes .5 --hash-frames --compare-notebook previous.ipynb
```

`output/practice.json` is the driving game's result. `output/comparison/turns.jsonl` records both actions and hashes of the actual game JPEG and full serialized request. `comparison.json` reports the consecutive agreements and first difference or error. A slow second player gets at most four queued requests and one in flight. A full queue stops the comparison at the first missed turn. A participant error, repeated observation, or interrupted session has its own status. Fully agreeing on delivered turns can include a shortened game. The original practice receipt supplies the game clock and completion result.

The independent verifier compares the frame and result of each acknowledgment. It reports variations in the host's exact application frame within a decision interval separately. The two players in the shared run receive the same original acknowledgment bytes. The feature saves time evaluating two versions while they agree. A changed move can lead to a different future, which needs another live run. Each host timing uses one cold run per configuration on this course.

## Check the originals

Extract the [original receipts](https://github.com/lucronn/sdcp/releases/tag/live-notebook-comparison-practice). From this directory run the checks below. `film.py EXTRACTED_MAC_RECORDS comparison.mp4` rebuilds the recording with Pillow, FFmpeg and the repository's fonts.

```sh
python check.py EXTRACTED_MAC_RECORDS mac
python check.py EXTRACTED_MAC_RECORDS mac --board
python check.py EXTRACTED_UBUNTU_RECORDS ubuntu
python -m unittest test_practice_compare.py
```
