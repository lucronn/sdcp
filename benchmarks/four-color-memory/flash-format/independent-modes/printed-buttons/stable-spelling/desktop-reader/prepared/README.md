# Reading a game button inside the first turn

The contest player located the buttons on a new browser panel. SDCP’s desktop text reader raised the number of correct choices from **2 to 10 on 12 targets**. It left all 12 duplicate or absent choices alone. A private Kaggle CPU audit with internet off reproduced every choice from the same pictures. The two misses were “Close Panel” and “Reset Zoom”. [17-second replay](https://lucronn.github.io/sdcp/#replay-fab3742f3f73d31f) · [Original browser pictures and all choices](../) · [Private audit](../kaggle-pixels.json)

The first notebook started the English reader when the first unresolved button appeared. The revision starts it before the organizer accepts its first request. Only the server entry cell changed. Across eight alternating pairs of new processes, both versions received byte-identical requests and returned the same click. [Entry change](notebook-entry.patch) · [Notebook cell comparison](notebook-cells.json) · [Eight pairs](mac-startup.json)

| Mac median | Start during first turn | Start before play |
| --- | ---: | ---: |
| Launch until ready | 980 ms | 1,082 ms |
| First request until reply | 169 ms | 69 ms |
| Launch through first reply | 1,203 ms | 1,154 ms |

In a separate 30-second Mac game the current public download waited through all 149 turns. A clean installation of the experimental download started from the same picture and seed, received all 596 pictures and completed **six rounds**. In a direct cold-versus-prepared run the first reply fell from 191 ms to 80 ms. On the duplicate menu the prepared version withheld every click. [Public downloads playing the same opening](public-mac-game.json) · [Cold and prepared Mac recordings](mac-games.json)

On Ubuntu the first reply fell from **333 to 212 ms**. Both versions selected the right button and missed the next decision on frame 8. Both received the four intervening pictures with their frame-12 requests. The independent scorer confirms all 596 pictures and six rounds in each game. The 149-decision gate still failed. [Original Ubuntu games](ubuntu-games.json) · [Acceptance criteria](registration.md) · [Notebook and raw camera recordings](https://github.com/lucronn/sdcp/releases/tag/prepared-desktop-ocr)

The four standard organizer games matched the selected download on all 596 controls and decision-time pictures on each host. Both Ubuntu offline save layouts passed. The prepared notebook passed 891 installed tests and completed its own private Kaggle CPU save with all six native helpers. [Mac controls](mac-stock.json) · [Ubuntu controls and save layouts](ubuntu-stock.json) · [Private save](hosted.json)

In the separate 32-episode replay, every one of 6,418 decisions matched the original controls in forward order and again in reverse order, on Mac and Ubuntu. The sensitivity check first detected a different keypress on frame 48. Of the 17 qualification checks, the Ubuntu timed opening failed. [Mac replay](mac-boundaries.json) · [Ubuntu replay](ubuntu-boundaries.json) · [All 17 decisions about release eligibility](qualification.json)

## Reproduce

Run `python3 verify.py` here to recompute qualification from the published receipts. Run `python3 build_prepared.py COLD_SOURCE ORGANIZER_KIT EMPTY_OUTPUT` to rebuild from the source archive of the [cold reader release](https://github.com/lucronn/sdcp/releases/tag/desktop-ocr-menus). Both releases include their game recordings. The prepared release also includes the four standard games and the per-turn records for the 32-episode replay on each host. [Release files and checksums](archives.json) · [Mac and Ubuntu comparison workflow](https://github.com/lucronn/sdcp/actions/runs/51710361259) · [Ubuntu episode replay](https://github.com/lucronn/sdcp/actions/runs/51710649195)

[Correction and verification of the organizer’s original request history](https://github.com/lucronn/sdcp/tree/main/benchmarks/four-color-memory/camera-history)
