# The puzzle notebook fits on Kaggle

Kaggle rejected the notebook that qualified on Linux. Its client sent **1,054,269 bytes**. Packing just the seven native source files brought the upload to **996,613 bytes**. Kaggle completed the private CPU save with the competition input attached and Internet access disabled. [Upload sizes and server response](size.json) · [Kaggle version receipt](hosted.json)

The player code and the organizer's entry point are identical across the two downloads. Only the build cell changed. It unpacks the seven source strings before calling the same compiler. The downloaded source archive also contains the plain C and C++ files. [Cell and compiler-input comparison](equivalence.json) · [Builder change](builder.patch)

## What ran

Kaggle returned all 27 cells, all seven x86-64 shared libraries and the organizer's single placeholder row. The puzzle library exports `shorter_fifteen_route`. The hosted save records a packaging result. The game scores come from practice. [Native files and hashes](helpers.json) · [Hosted Parquet output](hosted-placeholder.parquet)

The notebook pulled back from Kaggle played the four starter games on Mac. At all **596 decisions** the game picture and chosen control matched the Linux-qualified release's Mac recording. All 592 input acknowledgment timings and the four displayed scores matched the previous notebook through the normal local entry. An older recording matched 590 of 592 acknowledgment timings. Two flight inputs were accepted one frame earlier in both normal-entry runs. Each game drew 600 frames. The compact source package passed 943 tests. [Four-game comparison](returned-circuit.json) · [Package identity](package.json)

The earlier first attempts on two unseen Ubuntu sliding puzzles finished in **54 versus 54** slides and **63 versus 51** slides. The quicker finish took **20.6 seconds**, down from **25.4 seconds**. [Watch both games](https://lucronn.github.io/sdcp/#replay-3a31025af6f09c00) · [Original Linux measurements](../../../numbered-tiles/keyboard-shortcuts/native-route-pilot/linux/)

## Reproduce

With Python 3.12, a C++17 compiler, libjpeg development headers and [the organizer dependencies](../../public-roster/owned-reader/arm-linux/requirements.txt), run `python reproduce.py /tmp/packed-puzzle` in this directory. The script rebuilds the public assets, checks the Kaggle notebook and shared libraries, and recounts both starter circuits. On x86-64 Linux, run `python hosted_replay.py /tmp/packed-puzzle fresh-b` to execute the exact Kaggle binary against that board's original requests. The other case names are `fresh-a` and `known`. [Source, notebook and original records](https://github.com/lucronn/sdcp/releases/tag/fifteen-kaggle-package) · [Tracked verification](https://github.com/lucronn/sdcp/issues/283)
