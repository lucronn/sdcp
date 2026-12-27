# One more move

I moved a collision with a wall 8.8 seconds earlier.

On the third try, the player needed to wait a turn for a moving flower. Waiting costs one unit of charge. I moved that wait to just before a battery. Both players came away with **49**. The original player still had to pay for its wait later.

[Watch the 32-second comparison](../../../media/practice-demos/maze-early-refill/one-charge.mp4) · [Measurements](results.json) · [Test plan](protocol.md) · [Issue 318](https://github.com/lucronn/sdcp/issues/318)

## November 28 practice game

| What I measured | Current player on Ubuntu | Earlier wait on Mac | Earlier wait on Ubuntu |
| --- | ---: | ---: | ---: |
| Charge after refill | 49 at 136.0 s | 49 at 136.4 s | 49 at 136.4 s |
| Charge on floor four | 27 at 148.0 s | 28 at 148.2 s | 28 at 148.2 s |
| Charge on floor five | 0 at 166.8 s | 1 at 166.8 s | 1 at 166.8 s |
| Out of charge | 166.8 s | 167.8 s | 167.8 s |
| Best score in four minutes | 36 at 230.6 s | 36 at 231.8 s | 36 at 231.8 s |

I reached floor five alive. The first clear screen at 167.4 seconds showed the nearest battery three steps away. I had one move. The player pressed Down. The charge counter hit zero.

That attempt scored **30** for both players. Both got their best score on the following attempt, with nine nutrients on floor four. The [test](protocol.md) required more than 36. I kept the [current notebook](../../ring-stacking/brief/selection.json).

## What changed

On a retry, the player checks the route it saw earlier. It looks for a battery before a paid wait and a later harvest. If moving the wait would save charge on that route, the player checks the visible wall, the route to the stairs and the time left. It sends one arrow and reads the next screen. [Code](wait.patch) · [Tests](test_early_wait.py)

The first **671** replies matched the [earlier game](../flower-return/series-results.json). At 134.4 seconds the two Ubuntu runs showed the same picture. The original went down. The new player pressed right into the wall. At 134.8 seconds it was still on the same tile, down one charge. The original player tapped the wall at 143.2 seconds. The new rule fired once in each trial. [First change](prefix.json) · [Mac replay](mac-trace.json) · [Ubuntu replay](ubuntu-trace.json)

I checked all 102 kit files and ran 1,037 installed tests on each host. The two new games agreed on all 1,199 decisions, visible counters and decoded boards. The JPEG bytes differed on every frame. Each game had 1,198 following confirmations. I used the first run on each host. [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52100147162) · [Trial package](package.json)

## Reproduce the comparison

I used the [selected source archive](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions), the organizer kit and Python 3.12 with the [organizer packages](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Place the selected `practice-source.tar.gz` in this directory and unpack the kit into `kit/`. Use Git, a C/C++ toolchain and libjpeg for the build, GitHub CLI for downloads, Zstandard for playback, Pillow and FFmpeg for the film.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B replay.py selected trial/installed kit selected > check-prefix.json
diff -u prefix.json check-prefix.json
python -B replay.py mac trial/installed kit macassets > check-mac.json
diff -u mac-trace.json check-mac.json
python -B replay.py ubuntu trial/installed kit ubuntuassets > check-ubuntu.json
diff -u ubuntu-trace.json check-ubuntu.json
python -B review.py selected macassets ubuntuassets > checked.json
diff -u results.json checked.json
python -B record.py selected ubuntuassets one-charge.mp4 > checked-film.json
```

The [replay](replay.py) reads the earlier camera only as far as the first changed command. Each trial then uses its own camera through the end of the game. The [comparison](review.py) checks the recorded decisions, subsequent confirmations and visible counters. The [film](record.py) shows enlarged Ubuntu frames, with the refill, floor four and best scores aligned by event. “Observing” means the player sent no move. A wall tap spends charge. [Frame hashes](film.json) · [Trial files and hashes](archives.json) · [Original files and hashes](../flower-return/series-archives.json) · [Practice recordings and notebook](https://github.com/lucronn/sdcp/releases/tag/maze-early-refill)
