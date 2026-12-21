# Two charge and the stairs next door

On floor 30 the player had **1,260 points, 42 food and two charge**. The stairs were one move left. The nearest battery was three moves away. It went down, then right, and the next picture showed zero charge. The original notebook's flower-chasing retry skipped its existing check for nearby stairs. I reproduced all 1,911 replies through the decision, including the reply to the original score photo. [Watch the decision in the full game](https://lucronn.github.io/sdcp/#replay-766ce2a27e262652?t=382) · [Original decision trace](peak-decision.json)

I changed how this retry handles its last two or three moves. If the first step still puts a battery or a moving flower within reach, it keeps chasing. Otherwise it takes an adjacent exit when the next floor is worth at least as many points as another flower. The check uses the walls, the pictured pickups and the charge left. [Player change](player.patch) · [Reachability tests](test_last_chase_exit.py)

On the December recording the new notebook matched the first **1,910** replies, then sent Left on the pictured decision at 6:22.2. It matched all **17,994 replies** on six other ten-minute recordings. Those replays establish which move changes. A new game has to show whether the player reaches the next floor. The registered trial requires more than 1,260, retention on four other boards, the four regular games and a repeat. [Archived comparisons](archive.json) · [Live experiment](https://github.com/lucronn/sdcp/issues/86)

## Reproduce the archived moves

From this directory, use Python 3.12, NumPy, Pillow, Polars, Git, `zstd` and the organizer's public SDK. The SDK directory contains `games.json` and the `gga/` package. The verifier builds the notebook from the portable source archive, compares its moves with the public game records, then reverses the patch and rebuilds the parent to reproduce its decision. It verifies the hash of each input photo recovered from the opening archives.

```sh
python verify.py --sdk /path/to/public-sdk
```

The experimental notebook SHA-256 starts with `4c5b7891`. Its two builds each passed **488 tests**. Six native helpers compiled in the clean source directory. [Portable source](practice-source.tar.gz) · [Notebook and source checksums](identity.json) · [Clean-build test log](rebuilt-tests.txt)
