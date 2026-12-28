# The second turn

I ran the exact download from [the previous build](../trail-escape/hosted.json) in a clean Python process. At 0.2 seconds it pressed Space in the ring puzzle and clicked Play in the color game. Both commands succeeded. At 0.4 seconds both controllers tried to load a file that existed only in my practice directory. [Two tracebacks](parent-replay.json)

Both controllers wanted the same five lines of Python. The function checks that the game received the command, ran it on time and reported success. I put it in [its own file](action_receipt.py) and added it to the notebook. That added 586 bytes to the upload.

| New 30-second practice | Pictured result | Decisions reproduced from the Kaggle download |
| --- | --- | ---: |
| Ring puzzle | Seven legal transfers, solved in 10.9 seconds | 149 / 149 |
| Odd tile | 24 correct choices, zero wrong, all three lives left | 149 / 149 |

Each run rendered 600 frames. The player received 596 camera samples, sent all 149 replies and received all 148 available acknowledgments. The final reply was a skip. The player also clicked Play once. A changed board confirmed 23 choices. A change in the displayed round with all lives intact confirmed the last one. [Picture checks](scored.json) · [Original camera streams, 8.4 MiB](cameras.tar.xz)

## Three different checks

- **Old recordings.** The repaired player finished both recordings in isolation. It reproduced 297 of the 298 historical actions. Its Play click was one pixel above the earlier player's click. The previous Kaggle download had the same difference before crashing. [Historical replay](old.json)
- **New games.** The packaged player played the two public games through the offline gateway. I replayed each request from those runs with just the emitted Python files and the organizer SDK. On the fresh streams, the old download made both first moves exactly and crashed on the next turn in each game. The candidate and the version Kaggle returned both matched all 298 decisions. [Previous download](same-failure.json) [Local](matched.json) · [Downloaded](download.json)
- **Release.** The check walks imports inside functions too. It caught both missing dependencies in the parent and resolved 251 import statements across 33 files in the new player. The four starter games matched all 596 pictures and actions. Kaggle returned 35 matching source cells and seven compiled helpers from a private offline CPU save. I selected it for practice. These are public practice results. [Before](parent-imports.json) · [After](imports.json) · [Starters](stock-comparison.json) · [Kaggle](hosted.json) · [Selection](selection.json)

## Recheck the evidence

I rebuilt the entire chain from the [released practice source](https://github.com/lucronn/sdcp/releases/download/bar-redraw/practice-source.tar.gz) and got the same notebook byte for byte. The [rebuild script](rebuild.py) checks the earlier notebooks as it goes. Use the [source and organizer kit setup](../unfamiliar-game-coverage/README.md) and Python 3.12 with the practice runner’s packages. Run these commands from this directory with a fresh build folder.

```sh
python -B -m unittest test_imports test_receipts
python -B rebuild.py "$SOURCE" "$KIT" .. build
tar -xf cameras.tar.xz
python -I -B replay.py "$SOURCE" "$KIT" .. build/receipts/sdcp-contest.ipynb ring shade replay-result.json
```

The camera archive contains the original JPEGs, timing, action records and gateway output. The [live verifier](score.py) also checks the installed notebook and server receipt in the original practice directory. The [ring](../ring-stacking/protocol.md) and [tile](../odd-color-tiles/protocol.md) protocols specify the games, seeds and viewports. Reuse their wide boards. [Inputs](source.json) · [Build](build_receipts.py) · [Notebook digests](build.json) · [Import checks](check_imports.py) · [Issue 366](https://github.com/lucronn/sdcp/issues/366)
