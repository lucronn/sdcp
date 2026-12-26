# Which way does the empty square move?

I gave both notebooks the same keyboard instructions. The previous download made **zero moves in four games**. The new one solved **all four**. On the 4×4 puzzle, its first Up press moved the empty square down in one game and up in the other. It read the result and used that setting for the rest of the game. [Watch the organizer pictures](https://lucronn.github.io/sdcp/#replay-cc328d4901d3805e)

| Board | Arrow controls | Previous moves | New moves | New solve time |
|---|---|---:|---:|---:|
| 3×3 | Move the tile | 0 | 24 | 10.4 s |
| 3×3 | Move the gap | 0 | 26 | 10.8 s |
| 4×4 | Move the tile | 0 | 61 | 24.8 s |
| 4×4 | Move the gap | 0 | 59 | 24.0 s |

The board and goal came from Simon Tatham’s Fifteen. Both arrow settings are built into the game. I selected its preference and seed on the fixture side. Every keyboard run received the same anonymous brief. For each board size, both settings and both notebooks started from the same shuffle. Each run lasted 30 game seconds. An independent reader checked 170 adjacent swaps against the numbered pictures and accepted input receipts. A completed, pictured board determined each win. [Original game instructions](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/fifteen.html) · [Registered comparison](registration.md) · [All ten results](results.json)

The player first looks for an axis with room on both sides. A keypress on that axis reveals which way the blank travels. At a corner, the key can do nothing. The player can try one perpendicular key and waits for a visible swap before assigning directions. Replaying the original 3×3 games in tile, gap, tile order through one running notebook reproduced all 447 live replies. [Direction code](planner.patch) · [Episode replay](boundaries.json)

In the mouse control both notebooks solved the puzzle in 10.8 seconds and issued the same 149 actions. Three camera pictures differed by 41–44 pixels each. That missed my exact-picture check, so this is an experimental download. I also ran the previous notebook against itself on the same game. It repeated 149 of 149 actions and 146 of 149 decision pictures. All 149 pictures from that repeat matched the trial. Given either original recording, both notebooks reproduced all 149 original actions. On the four public games the trial matched all 596 previously recorded responses. The installed package passed 912 tests on this Mac. [Mouse comparison](click-diagnostic.json) · [Same-notebook repeat](click-repeat.json) · [Public-game replay](stock.json) · [Installed suite](installed-tests.txt)

### Reproduce the result

Download the release assets to one directory. With the organizer SDK and practice environment installed, run `python verify.py RELEASE_DIRECTORY ORGANIZER_SDK` here to rescore the original games. To rebuild the notebook, run `python build.py PREVIOUS/practice-source.tar.gz ORGANIZER_SDK NEW_DIRECTORY` using the selected parent download. The archive checksums identify every input and output. [Trial notebook, upstream build and full camera archives](https://github.com/lucronn/sdcp/releases/tag/numbered-tile-arrow-direction) · [Selected parent](https://github.com/lucronn/sdcp/releases/tag/snake-selected-camera-rows) · [Archive checksums](archives.json) · [Issue 250](https://github.com/lucronn/sdcp/issues/250)
