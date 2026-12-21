# Two charge and the stairs next door

On floor 30 the player had **1,260 points, 42 food and two charge**. The stairs were one move left. The nearest battery was three moves away. It went down, then right, and the next picture showed zero charge. The original notebook's flower-chasing retry skipped its existing check for nearby stairs. I reproduced all 1,911 replies through the decision, including the reply to the original score photo. [Watch the decision in the full game](https://lucronn.github.io/sdcp/#replay-766ce2a27e262652?t=382) · [Original decision trace](peak-decision.json)

I changed how this retry handles its last two or three moves. If the first step still puts a battery or a moving flower within reach, it keeps chasing. Otherwise it takes an adjacent exit when the next floor is worth at least as many points as another flower. The check uses the walls, the pictured pickups and the charge left. [Player change](player.patch) · [Reachability tests](test_last_chase_exit.py)

On the December recording the new notebook matched the first **1,910** replies, then sent Left on the pictured decision at 6:22.2. It matched all **17,994 replies** on six other ten-minute recordings. Those replays establish which move changes. The fresh game below checks the changed reply. The registered trial requires more than 1,260, retention on four other boards, the four regular games and a repeat. [Archived comparisons](archive.json) · [Live experiment](https://github.com/lucronn/sdcp/issues/86)

## The fresh December game

The two notebooks gave the same first **1,910 replies**. With two charge on floor 30, the previous player went down toward a battery three moves away. The revision went left onto the stairs. At **6:22.6** the screen showed floor 31 and **1,302 points**. The ten-minute best went from **1,260 to 1,302**. The candidate answered all **2,999** scheduled turns. The other dated boards, four regular games and the rebuilt repeat determine whether this notebook is selected. [Side-by-side recording](one-move-to-the-stairs.mp4) · [Full original game](full-december.mp4) · [Best score picture](december-best.jpg) · [Timing and results](fresh-december.json)

[First pictured arrival on the next floor](next-floor.jpg) · [Original gateway records](december.tar.xz) · [Pictures around the turn](exit-pictures.tar.xz)

Run `python live_december.py --source /path/to/unpacked-practice-source` to read both scorecards and check the recorded pixels and controls.

## Notebook decision

The five clean ten-minute games scored **1,302** on December 11, **957** on September 14, **1,911** on June 8, **1,566** on December 21 and **700** on October 3. The four short games matched 596 of 596 consecutive pictures and replies. The rebuilt December run matched its first 1,949 of 1,949. Selected after the registered games. [Watch the rebuilt repeat](rebuilt-repeat.mp4#t=382) · [Five-game result](cohort.json) · [Notebook decision](selection.json)

## Reproduce the archived moves

From this directory, use Python 3.12, NumPy, Pillow, Polars, Git, `zstd` and the organizer's public SDK. The SDK directory contains `games.json` and the `gga/` package. The verifier builds the notebook from the portable source archive, compares its moves with the public game records, then reverses the patch and rebuilds the parent to reproduce its decision. It verifies the hash of each input photo recovered from the opening archives.

```sh
python verify.py --sdk /path/to/public-sdk
```

The experimental notebook SHA-256 starts with `4c5b7891`. Its two builds each passed **488 tests**. Six native helpers compiled in the clean source directory. [Portable source](practice-source.tar.gz) · [Notebook and source checksums](identity.json) · [Clean-build test log](rebuilt-tests.txt)
