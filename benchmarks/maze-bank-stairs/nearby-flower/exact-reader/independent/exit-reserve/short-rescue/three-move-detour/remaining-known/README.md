# Replaying three ten-minute maze games

The new player matched all **8,997 screens and moves** from the three earlier high-scoring runs. Its first life reached floor 50 in July and peaked on floor 54. June reached floor 84 with 117 food and **9,828 points** with 0.4 game seconds left. These are visible practice scores. The organizer reported the official score as unavailable.

| Board | Earlier high | New peak | Moves replayed from the old recording | Moves replayed with patch | Patch size |
| --- | ---: | ---: | ---: | ---: | ---: |
| [July 23](july.json) | 4,266 | 4,266 | 1,935 | **2,999** | [2,311 bytes](july-patch.json.gz) |
| [November 11](november.json) | 3,692 | 3,692 | 1,889 | **2,999** | [1,826 bytes](november-patch.json.gz) |
| [June 15](june.json) | 9,828 | 9,828 | 2,753 | **2,999** | [214 bytes](june-patch.json.gz) |

![Three original score screens above the number of moves reproduced before and after patching each recording](replays.png)

The old recordings kept every delivered move and the score whenever the counters were readable. On some screens the reader could see only part of the board, and the recorder discarded that reading.

The same notebook played each board again through the Mac practice organizer. The new recorder kept partial readings. A reading can fill an old gap only while the two games have the same sequence of screens and accepted moves. One different move ends the comparison at that turn. [Rules registered before play](../known-boards.md) · [Control and picture checks](check.py)

The three patches restore 123 readings in **4,351 additional bytes**. The notebook then reproduces all 8,997 decisions using the earlier turn records and each game's first 60 JPEGs. I ran playback with the later game archives outside its input directory. Twenty-one July opening pictures were already in the public repository and are reused by digest. [July native replay](july-replay.json) · [November native replay](november-replay.json) · [June native replay](june-replay.json)

Each new game answered all 2,999 scheduled turns with zero control errors. The original July run retained a JPEG of floor 50 at frame 7,256. Its hash also matches the picture delivered on that turn in the new game. All six known boards now qualify for the two fresh comparisons. [July game and receipts](detour-july.tar.xz) · [November game and receipts](detour-november.tar.xz) · [June game and receipts](detour-june.tar.xz) · [Fresh-board protocol](../fresh-boards/)

## Reproduce a game

From this directory, use a Python environment with Pillow, NumPy and Polars. The native replay also needs the frozen `0428e64d` notebook, a C compiler and the unpacked organizer directory containing `games.json`. [Notebook builder](../build.py)

```sh
python check.py july
python recover.py audit july
python recover.py replay july /path/to/candidate.ipynb /path/to/organizer-python
```

The first command checks the current and earlier scores against the original JPEGs, turn receipts and organizer output. The second rebuilds the patch from the two games and checks the recorded decisions. The third runs the notebook on the earlier recording, once as captured and once with the patch. Playback needs that game's opening pictures, old ledger and patch. The later game archive is used only to build or audit the patch. Substitute `november` or `june` to check the other dates. [Optical patch format](optical_patch.py) · [Native replay and audit](recover.py)
