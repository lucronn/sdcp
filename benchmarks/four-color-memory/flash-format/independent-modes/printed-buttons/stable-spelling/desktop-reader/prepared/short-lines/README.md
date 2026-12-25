# How much CPU does it take to read two buttons?

On the original Ubuntu menu, the agent found two button interiors in the picture. It read each twice at different contrasts and checked that both readings agreed. The Linux English reader used four threads by default. This revision limits that child process to one thread. It uses the same pixels, English model, confidence rules and organizer controls. The other 29 notebook cells are identical. [Two-line source change](worker.patch) · [Original menu JPEG](ubuntu-opening.jpg) · [Frozen comparison](registration.md)

![The OCR worker used 160 ms of CPU by default and 40 ms with one thread. The complete button decision took 74 ms and 71 ms respectively.](ubuntu-timings.png)

Eight fresh pairs ran in alternating order on a native four-CPU Ubuntu runner. CPU time sums the work of all threads in the OCR process. Worker CPU time fell **75%**, from 160 to 40 ms. The measured decision took **4.3% less elapsed time** in isolation, below the registered 20% target. The four TSV results, including text, confidence and coordinates, were byte-identical in every pair. On the Mac the library already used one thread and the decision took about 42 ms in both versions. [All Ubuntu calls](ubuntu-readings.json) · [All Mac calls](mac-readings.json) · [Recompute the checks](verify.py)

Both notebooks reproduced all 24 archived screen choices on each host, including all 12 absent or duplicate choices. With the English model removed, both repeated all 24 previous optical answers. The frozen notebook passed 891 installed tests. A private Kaggle CPU save with internet disabled compiled all six native helpers. [Installed tests](installed-tests.txt) · [Kaggle receipt](hosted.json)

## Games on the organizer clock

On the first Ubuntu pair, both players clicked the same button at the same coordinates. The default reader replied in **159 ms**, missed the frame-8 decision and received pictures 5–8 in the history on decision 12. It cleared six rounds. The single-thread reader replied in **127 ms**, received every picture and cleared **six rounds**. On the duplicate menu both withheld every click. On Mac both versions cleared six rounds on the unique menu and withheld every click on the duplicate. [Watch the 13-second Ubuntu comparison](https://lucronn.github.io/sdcp/#replay-388068940791a6c6) · [Ubuntu records](ubuntu-games.json) · [Mac records](mac-games.json) · [Registered results](results.json)

## Four Ubuntu starts

Three fresh CI machines repeated the unique menu with the order reversed in A and C. Each pair used the same original game seed, opening picture, and two notebooks. The first reply was faster on **all four** single-thread games. The median fell from **175 to 136 ms**. All eight games received 596 pictures and reached six rounds. **Two of four** single-thread games and **zero of four** default-thread games received a decision on frame 8. In the other six, frame 12 carried the four intervening pictures. The three-rematch requirement was missed, so the notebook remains experimental. [Registered rematches](rematches.md) · [All four original game pairs rescored](ubuntu-rematches.json)

| Pair | Default first reply | One-thread first reply | Decisions, default / one thread |
| --- | ---: | ---: | ---: |
| Initial | 159 ms | 127 ms | 148 / 149 |
| A | 191 ms | 145 ms | 148 / 148 |
| B | 211 ms | 160 ms | 148 / 148 |
| C | 143 ms | 103 ms | 148 / 149 |

## Practice release checks

Two clean public downloads rebuilt with all 102 pinned organizer files. On the same 30-second Mac opening, the selected download waited through 149 turns and the one-thread prerelease cleared six rounds. Both received all 596 pictures. [Download identities](public-downloads.json) · [Original games](public-game.json)

Across the four stock games, each host matched all 596 controls and decision-time pictures. Each also matched 6,418 recorded controls in both orders of the 32-episode replay. The deliberately different comparison first diverged at frame 48. Both Ubuntu offline save layouts passed. Thirteen of the 14 practice selection checks passed. The two missed Ubuntu openings kept the new build experimental. [Selection decision](qualification.json) · [Mac stock games](mac-stock.json) · [Ubuntu stock games](ubuntu-stock.json) · [Mac episode replay](mac-boundaries.json) · [Ubuntu episode replay](ubuntu-boundaries.json)

## Reproduce

Run `python build.py PREPARED_SOURCE ORGANIZER_KIT EMPTY_OUTPUT` to rebuild from the prepared reader’s source. With both packages installed and psutil available, run `python measure.py PREPARED_PACKAGE NEW_PACKAGE ORGANIZER_KIT measurements.json` to replay all eight pairs and both engine conditions. Run `python verify.py` to recheck the original registered measurements. Set `PYTHONPATH` to the pinned organizer kit. Run `python rematches.py INITIAL_UBUNTU_ARCHIVE WORKFLOW_DOWNLOAD_DIRECTORY report.json` to rescore all four pairs from the original organizer cameras.

The release contains the frozen notebook, its build source and the camera recordings. [Experimental download](https://github.com/lucronn/sdcp/releases/tag/one-thread-menu-reader) · [Release checksums](archives.json) · [Original Ubuntu workflow](https://github.com/lucronn/sdcp/actions/runs/51712665500) · [Three fresh Ubuntu runners](https://github.com/lucronn/sdcp/actions/runs/51713110053)

[Correction and verification of the organizer’s original request history](https://github.com/lucronn/sdcp/tree/main/benchmarks/four-color-memory/camera-history)
