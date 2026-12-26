# Fifteen in fewer clicks

My previous player finished this sliding puzzle in **116 clicks and 46.8 seconds**. The new one finished the same shuffle in **44 clicks and 18.0 seconds**. Fifteen lets one click slide a whole row or column. Just combining straight runs in the old route would still take 94 clicks. After the fourth click, the player read the new board and found a 40-click finish. [Watch both complete games](https://lucronn.github.io/sdcp/#replay-a42658f0e54f9d1f)

The original 40-second run ended before the previous notebook finished the fresh 4×4. I gave both players 80 seconds on that same board for the full comparison in the film. Both reproduced their original click sequences up to the first game's cutoff. The earlier notebook’s full route used 116 clicks on the Mac. The new route used 44, including 23 clicks that moved more than one tile. [80-second comparison](long-clock.json) · [Combining straight moves versus searching](routes.json)

| Game | Host | Clock | Previous notebook | Trial notebook |
|---|---|---:|---|---|
| 4×4 clock challenge | Mac | 20 s | 50 clicks, time expired | 47 clicks, 19.2 s |
| 4×4 clock challenge | Ubuntu | 20 s | 49 clicks, time expired | 47 clicks, 19.2 s |
| Fresh 3×3 | Mac | 40 s | 25 clicks, 10.4 s | 15 clicks, 6.4 s |
| Fresh 3×3 | Ubuntu | 40 s | 25 clicks, 10.2 s | 15 clicks, 6.2 s |
| Fresh 4×4 | Mac | 40 s | 100 clicks, time expired | 44 clicks, 18.0 s |
| Fresh 4×4 | Ubuntu | 40 s | 99 clicks, time expired | 44 clicks, 18.0 s |

On the two fresh Mac games, the trial issued 59 clicks and the previous notebook issued 125 during the registered clocks. The 80-second comparison above measures the complete routes. Each distinct board had the same numbered opening in both notebooks. The Ubuntu gateway delivered 98 decisions per 20-second game and 198 per 40-second 4×4 game, one fewer than scheduled in each. A separate reader checked each changed board against the click position, the organizer receipt and every tile that had to shift. [Registered test](registration.md) · [Mac cameras scored](mac.json) · [Ubuntu cameras scored](ubuntu.json) · [Longer clock registration](longer-clock.md)

The player enables this move when the brief explicitly says one click can shift the tiles in the gap’s row or column. It starts with a legal route, combines straight runs and searches alternative destinations. It keeps a complete route and spends at most 1,400 queue removals on each confirmed board. The full numbered shift must appear before the player advances along that route. On five earlier keyboard and plain-click recordings it reproduced all 745 decisions. On the four public-game recordings it matched the parent’s 596 replies. Both installed suites passed 917 tests. [Planner source](planner.patch) · [Earlier game checks](compatibility.json) · [Mac tests](mac-tests.txt) · [Ubuntu tests](ubuntu-tests.txt)

I also checked 64 randomly shuffled solvable boards without a browser or game clock. Every route finished in order. Search used fewer clicks than straight-run compression on 16 of 32 small boards and 28 of 32 large ones. The other routes tied. On the fresh 4×4 live game, the first reply took 116 ms, compared with 104 ms before. [All generated boards](random-boards.json) · [Live response timings](routes.json)

On Ubuntu the trial solved all three registered boards in 19.2, 6.2 and 18.0 seconds. The first Linux job saved all six games but marked the result failed because my reporter also required the previous player to win. Issue 251 required the trial to win. The corrected job re-read the same images and reproduced every original move record. [Original Linux run](https://github.com/lucronn/sdcp/actions/runs/51904872530) · [Independent re-score](https://github.com/lucronn/sdcp/actions/runs/51905675673)

### Reproduce the measurement

Download the trial release assets to a directory and run `python verify.py RELEASE_DIRECTORY ORGANIZER_SDK`. The verifier checks the public file digests and independently reads both hosts’ original pictures. To rebuild the frozen notebook, run `python build.py PARENT/practice-source.tar.gz ORGANIZER_SDK NEW_DIRECTORY` with the source from the prior arrow-direction release. [Trial notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [Parent source](https://github.com/lucronn/sdcp/releases/tag/numbered-tile-arrow-direction) · [File checksums](archives.json) · [Fifteen’s documented controls](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/fifteen.html) · [Issue 251](https://github.com/lucronn/sdcp/issues/251)
