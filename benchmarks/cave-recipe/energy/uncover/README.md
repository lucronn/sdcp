# Moving the pointer to read Stone

Both Cavebots players saw the same building offer covering the same counter. The old player waited 4.8 game seconds. The trial moved the pointer and read **19 stone in 0.4 seconds**. The first 593 pictures and moves matched. The next picture, at 118.8 seconds, was the first time the players chose different actions. [Turn records and input receipts](results.json)

![Three original game crops show the covered counter and when each player could read Stone again](recovery.png)

## Ten minutes on the same September 6 board

| Mac player | Turns delivered of 2,999 | Confirmed digs | Paid buildings | Battle evidence |
| --- | ---: | ---: | ---: | --- |
| Installed | 2,999 | 38 | 4 | At least 9:59 in one battle |
| Early smelter | 2,999 | 27 | 3 | Defeat card at 9:02 |
| Early smelter with pointer recovery | 2,992 | 32 | 2 | Ended in battle, 6:51.6 continuously observed after the last gap |
| Same player on repeat | 2,999 | 32 | 2 | At least 9:59 in one battle |

On the repeat every scheduled picture arrived. The battle began at 0.8 seconds and was still on screen at 599.8. The checker verified a site heading on all 210 pictures where the tooltip hid the usual battle labels. All 70 moves cleared the counters in 0.4 seconds. The installed player survived just as long, confirmed six more digs and paid for two more buildings, so I kept it. [Repeat journal](games/mac-repeat.json.gz)

The early-smelter player restarted after its defeat. Its third building belongs to that second battle. Digs here require a changed tile and confirming stone readings. Buildings require a pictured offer, an accepted order and a subsequent debit. The organizer returned no numeric score. [Installed player, parent and defeat card](../full-battles/)

The first recovery run revisited the **same site 69 times**. Every pointer move was accepted. All 69 offers moved off the counters within 0.4 game seconds. The player and the separate picture checker agreed on all three returned numbers 64 times. At 168 seconds the game printed 28 stone and the player read 20. At 119.2 seconds both readers correctly found 19 stone and both misread the pictured 26 iron as 25. Moving the pointer fixed visibility. Reading the digits is a separate problem. [The 28-stone picture](pictures/575158ef40594fa7e775e4e2c7a326e95b65e58823e744833079bdda633c5787.jpg)

Twice, the next clear picture showed enough resources for the smelter the player had just left. It still finished with only the smelter at 33.8 seconds and the generator at 78.8 seconds. All 207 observations the ordinary reader marked unknown showed a real site heading and resource lettering. Seven scheduled observations were missing in three gaps. [First run](games/mac-uncover.json.gz)

## Linux

The same notebook ran for 126 game seconds on the VPS. It received 624 of 629 turns, made eight confirmed digs, and paid for a smelter and three generators. No building offer obscured the counters during that game. The episode took 517.4 wall seconds with a 900-second allowance. [VPS journal](games/linux-uncover.json.gz) · [VPS game pictures](https://github.com/lucronn/sdcp/releases/download/cave-counter-recovery/linux-uncover-pictures.tar.xz)

## Reproduce

Download the three picture archives into `games/` with `gh release download cave-counter-recovery --repo lucronn/sdcp --pattern "*-pictures.tar.xz" --dir games`. Run `python verify.py` with Pillow, NumPy and Polars. [Original game pictures](https://github.com/lucronn/sdcp/releases/tag/cave-counter-recovery) · [Archive hashes](picture-archives.json)

The verifier checks the archive hashes, notebook and observer identities, picture hashes, the held pointer and the accepted movement, and compares the first divergent decision with the original parent. The checker also reconstructs uninterrupted battle intervals, breaking at a missing scheduled turn or a picture it cannot classify. `python figure.py` redraws the comparison using Matplotlib. The repeat shares identical JPEGs with the first Mac archive. [Verifier](verify.py) · [Notebook identities](identity.json)

From this directory, rebuild the trial from the previous early-smelter notebook and compare the served policies on recorded pictures.

```sh
python ../../../racing-reserve/build.py parent.ipynb candidate.ipynb --evidence . --patch uncover.patch
python probe.py /path/to/extracted/parent
python probe.py /path/to/extracted/candidate
```

The full contestant suite passed 350 tests on Mac and 350 on Linux using the same test files and organizer kit on the Python path. [Test receipts](suites.json)

Both Mac and Linux gave the same replies on all twelve probes for each notebook. The probe uses the actual covered, clear and defeat pictures. It varies the input receipt, pointer, inspection and timing for the negative controls. [Parent replies](parent-cases.json) · [Trial replies](candidate-cases.json) · [Tracking issue](https://github.com/lucronn/sdcp/issues/39)
