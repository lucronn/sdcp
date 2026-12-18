# Remembering a flower in the maze

I kept the selected notebook. The trial improved on the previous April experiment by 61 points, but finished 67 below the selected agent. It reached a higher September score without using route memory on that board. [Scores and original pictures](results.json) · [Criteria published before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7852421622)

| Ten-minute game | Selected peak | Previous trial | New trial | New trial’s missed decisions |
|---|---:|---:|---:|---:|
| April 17 | 352 | 224 | 285 | 2 of 2,999 |
| September 16 | 1,504 | 1,504 | 1,600 | 3 of 2,999 |

Both trial games had zero action errors. The September runs matched for 375 decisions before two consecutive scheduled turns were missed. At the next shared frame the two agents already had different charge. The scores in the table come from the game screen. The organizer left the raw score empty and wrote 0.0 to each local results file. [Full comparison and output rows](results.json)

On a return visit to floor five, the maze agent had 12 charge and a choice. Walking straight to the stairs had left it with 10. It had seen this flower before, so it followed the same six moves, checked the screen after each one and entered the next floor with 17. The Linux VM reproduced the same pickup. [Decision receipts, scores and attempts](results.json) · [Linux comparison](linux.json)

![The six moves on the earlier and return visits, followed by the new floor. The yellow outline marks the player.](harvest.gif)

The participant stores up to 32 recent observations and 32 past crossings. Each crossing comes from its own play. To follow one again, it matches the last two pictured boards and the preceding control. Before continuing it checks the next 600 tiles, charge, nutrients and input receipt. In April it finished three remembered crossings. Each matched all 13 observations, including the exit. [Participant change](harvest.patch) · [Six participant tests](check_policy.py)

## Where the points went

On April’s second attempt, the selected agent and the trial both picked the floor-five flower and entered floor eight with 28 charge. Starting from the same picture on floor eight, the trial went up and the selected agent went right. They each collected two nutrients. The trial entered floor nine with **38 charge** and the selected agent had **20**. That attempt peaked at **285** and **126** respectively. [Second-attempt decisions and room balances](results.json)

On the third attempt the two agents made the same first 247 decisions. On floor six both had 25 charge. The selected agent went left and reached floor seven with 35 charge and three more nutrients. The trial went up and arrived with 14 charge and no additional nutrients. That attempt scored **315** for the selected agent and **99** for the trial.

The trial had already walked the profitable floor-six route on its second attempt. It took **56 decisions**. Its memory holds **32**. All 57 pictured boards and relative balances matched the selected agent’s later crossing. In an offline test, increasing memory to 64 let the participant find that route and predict exactly **35** charge at the exit. Its normal policy still skipped the lookup because it had no charge target for that room. The next experiment can change when the agent checks its memory. [Offline test](floor-six.json) · [Source turns and receipts](results.py)

## Reproduce

The two full Mac games each requested ten minutes. The Linux diagnostic requested four minutes. Its organizer reached the wall-time limit after 182.15 game seconds. All 910 decisions and all 873 comparable boards and HUD readings agreed with the Mac. Only two of the 910 JPEG files were byte-identical. [Linux measurements](linux.json)

The Mac ran six new checks and 76 existing maze tests. The Linux guest ran the six new checks. Both rebuilt the same candidate notebook. [Mac output](mac-tests.log) · [Linux output](linux-tests.log) · [Notebook hashes](identity.json)

With Python, Pillow and Polars installed, run the following from the public checkout.

```sh
python benchmarks/maze-harvest-memory/results.py
python benchmarks/maze-harvest-memory/prefix.py
python benchmarks/maze-harvest-memory/film.py
```

To build and test the participant, supply the previous next-floor notebook identified as `parent` in `identity.json`.

```sh
study=benchmarks/maze-harvest-memory
python benchmarks/racing-reserve/build.py parent.ipynb candidate.ipynb --evidence "$study" --patch harvest.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py candidate.ipynb runtime 27cfeb8a133804e38b843e6268d01c04399732b14ae7e175ab295979820bba3a
python "$study/check_policy.py" runtime -v
python "$study/floor_six.py" runtime
```
