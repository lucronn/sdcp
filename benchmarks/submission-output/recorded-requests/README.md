# Rechecking a contest player without drawing the game again

A full 30-second maze run took **48.35 seconds on Mac**. Two fresh notebook servers rechecked the same 149 decisions in **2.63 and 3.32 seconds**. On Ubuntu the live command took **88.17 seconds** and rechecks took **4.55 and 4.49 seconds**. The clocks include launching and stopping the notebook. The game still takes the original time to play. [Watch the 16-second comparison](../../../media/practice-demos/recorded-requests/check-two-players.mp4) · [Mac measurements](mac-maze.json) · [Ubuntu measurements](ubuntu-maze.json)

The four-in-a-row comparison stops after exactly **16 agreements**. On move 17, the previous player clicked column 2 and the current player clicked column 5. It took **1.44 seconds** to locate the difference. Two independent live games confirmed the same picture and both choices. After that move the players need separate live games to see what happens next. Rechecking the current notebook against its own recording matched all 149 turns. [Original actions and first differing picture digest](mac-board.json) · [Earlier live draw and win](../../four-in-a-row/forced-wins/seventeenth-drop/)

## How the measurement works

In a normal practice run, add `--record-requests`. The bounded evidence worker compresses each complete organizer request after the driving notebook replies. The record includes the current JPEG, camera history, previous input acknowledgment, held keys, game time, brief and tool descriptions. The practice receipt identifies the archive and turn log. Capture took 47.87 seconds on Mac and 81.20 seconds on Ubuntu in these individual runs. Run-to-run variation affects those times.

The replay command starts an actual notebook server. It verifies the practice receipt, organizer counts, request bytes, game time and camera in ledger order, sends each original request over the normal local relay and compares the returned control. A different action stops the comparison and saves its original photograph. Multi-game sessions retain one notebook process. A missing request, missing retry history or failed verification yields an incomplete comparison. Replaying a capped game checks only the turns the organizer delivered. [Recorder patch](record.patch) · [Replay code](practice_replay.py) · [Criteria registered before the run](registration.md)

## The ten-minute Linux limit

The selected notebook played one full-length public maze on a four-CPU Ubuntu x86-64 runner, with the original game date, seed settings and **840-second** allowance. The game clock reached **6:14.85 of 10:00**. The organizer drew **7,497 of 12,000 frames**. The notebook returned **1,874 decisions**. The organizer recorded **1,873 applications**, with the final reply arriving before the next application could be confirmed. There were zero input timeouts, refusals, drops or restarts. The camera's highest recorded score was 3,600. The public organizer saved 0.0.

Two fresh earlier-notebook processes independently matched all 1,874 recorded replies in **39.08 and 39.86 seconds**, including the final reply that lacks an application receipt. This tests the captured part of the game. The ten-minute readiness issue remains open. [Full original counts](ubuntu-full-maze.json) · [Native Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/51575721934) · [Readiness issue](https://github.com/lucronn/sdcp/issues/94)

The [Ubuntu receipts](https://github.com/lucronn/sdcp/releases/download/recorded-organizer-requests/ubuntu-maze-receipts.tar.gz) contain the original game, turn, Parquet and comparison ledgers from both job lengths. Extract them and run `python full_clock.py ubuntu-full` or `python verify.py ubuntu-short`. The downloadable complete request streams in the separate Mac archive cover the two short games. [Ubuntu archive identity](linux-receipts.json)

## What it costs to keep the camera

The first compression pass used **286.1 MB** for the maze and **11.8 MB** for the board. With a 64 MiB window the same raw request bytes take **35.4 MB and 1.90 MB**. The encoder can refer back to a JPEG that appeared several requests earlier. Both streams restored byte for byte and both compact recordings went through fresh notebook processes. The live writer uses this setting when the Zstandard command is available and can also write using the bundled PyArrow codec. Both formats use the same reader. [Maze byte counts and digests](maze-storage.json) · [Board byte counts and digests](board-storage.json) · [Repacking code](pack.py)

I also ran the compact writer directly in two new 30-second games. It used 35.38 MB for the maze and 1.89 MB for the board. Each matched the original 149 current images and actions. A single notebook process then repeated all 148 requests from a separate two-game circuit. Changing the recorded digest of frame 8 stopped another replay after its first verified turn. An initial three-second circuit was too short for the maze score reader. The successful repeat used 15 seconds per game. [Runtime, failure and source-suite checks](recording-checks.json) · [Fresh Ubuntu restoration without a browser](https://github.com/lucronn/sdcp/actions/runs/51576580838)

## Run it

Start with the selected [practice source release](https://github.com/lucronn/sdcp/releases/tag/pictured-disc-opening) and the organizer SDK. From this benchmark directory, install the feature beside the extracted practice runner. The existing notebook stays byte-identical.

```sh
python install.py /path/to/practice-source
python /path/to/practice-source/practice_notebook.py selected.ipynb fresh-run \
  --official /path/to/organizer --games blarglike --minutes .5 --record-requests
python /path/to/practice-source/practice_replay.py fresh-run newer.ipynb fresh-check \
  --official /path/to/organizer
```

With the [pinned Python dependencies](../public-roster/owned-reader/arm-linux/requirements.txt), run `python restore.py NEW_DIRECTORY` to fetch the selected release and original Mac receipts and repeat both comparisons. This reproduction uses no browser. [Download the two portable camera streams and native receipts](https://github.com/lucronn/sdcp/releases/tag/recorded-organizer-requests) · [Archive size and digest](archive.json)
