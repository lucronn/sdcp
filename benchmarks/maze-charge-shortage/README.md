# When one more battery detour helps

On April the agent reached the same fork three times after it had learned what the ordinary route cost. Twice it forecast **29 charge** at the stairs, kept walking right, and arrived with **29**. On the other visit it forecast **20**. The next room needed **21** to cross using stationary batteries. It turned up, collected both batteries and arrived with **35**. The selected notebook walked right from that exact picture and arrived with **20**. [Original fork picture](april/pictures/54a45fb32d43da91cf09f90fb2c871d1f12987fca478664d0743d8302efe9b11.jpg) · [Original trial exit](april/pictures/091b44a58324ffd7efdca3857e3e5ec42a61c169fd51e16b124161cc40896807.jpg) · [Every forecast and actual exit](results.json)

![The April game score across every attempt for both notebooks](april-scores.png)

The first **2,059 controls** matched on identical game pictures. At **412 seconds**, the first different arrow bought the fourth attempt six more floors. Its score increased from **140 to 320**. That attempt lasted 38.2 game seconds longer, so the fifth attempt began with 121.2 seconds left. It reached 240 before time ran out. The selected notebook had scored 352 on its fifth attempt. [April ledger](april/run.json.gz) · [Selected April ledger](../maze-next-floor/april-control-repeat/run.json.gz) · [Score trace source](score_trace.py)

| Ten-minute practice | Selected peak | Trial peak | Decisions, selected / trial |
|---|---:|---:|---:|
| April 17 | 352 | 320 | 2,999 / 2,999 |
| September 16 | 1,504 | 1,504 | 2,998 / 2,999 |

The organizer scheduled 2,999 decisions per date. The trial recorded 0 April and 0 September action errors. September produced no battery detours. The scores above come from the original game HUD. The local gateway returned an empty raw score and wrote 0.0 to each output row. April missed the release threshold, so I kept the selected notebook on both machines. An earlier April run stopped after 84.6 seconds and 423 decisions. I preserved it and started the ten-minute game from the same frozen notebook. [Published criteria](https://github.com/lucronn/sdcp/issues/33#issuecomment-7855123067) · [September ledger](september/run.json.gz) · [Both installed notebook hashes](registries.json) · [Interrupted run](interrupted.json)

The participant learns only from acknowledged controls and the visible boards and counters in its current episode. Both machines rebuilt or extracted the same frozen participant and passed five tests. Replaying the two complete selected ledgers on Mac and Linux produced byte-identical decisions at the observed forks. The score table contains live Mac practices. [Mac replay](mac-replay.json) · [Linux replay](linux-replay.json) · [Five tests](test_shortage.py)

## A missed flower

After the battery detour, the agent reached floor 16 with one charge. The floor needed **19** to cross using stationary pickups. Earlier on floor 11 it had twice witnessed a flower stepping into the same empty square after the ordinary arrow. On the third visit the agent moved up. The flower again stepped into the square to its right. A separate Linux practice reproduced the first six boards and controls and supplied the two original pictures below. The JPEG bytes differed across hosts. A future trial can measure whether changing the arrow catches the flower. [Witnesses](flower-witnesses.json) · [Linux boards and receipts](linux-source/window.json) · [Independent picture check](linux_source.py)

![The same square before and after the flower arrives in the separate Linux practice](linux-source/flower-step.png)

The Linux practice reached the organizer’s wall-time limit at **203.35 of 600 game seconds**. It covered all 1,016 scheduled decisions up to that point with zero action errors. Software rendering ran at 0.259 times real time. Both full ten-minute scores above came from the Mac. [Original organizer report](linux-source/gga_run_details.json) · [Terminal receipt](linux-source/terminal.json)

## Reproduce

From the public checkout, use Python with Pillow and Polars to check both complete games. The optional score chart uses Matplotlib. [Frozen notebook hashes](identity.json)

```sh
study=benchmarks/maze-charge-shortage
python "$study/evaluate.py"
python "$study/next_flower.py"
python "$study/linux_source.py"
python "$study/score_trace.py"
```

To run the frozen policy itself, supply the corrected two-battery parent with the SHA in the build record. The extractor builds its six native helpers for the local host. [Parent build](../maze-battery-pairs/both/identity.json)

```sh
study=benchmarks/maze-charge-shortage
python benchmarks/racing-reserve/build.py parent.ipynb trial.ipynb --evidence "$study" --patch shortage.patch
python benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py trial.ipynb runtime 8b0b397e0196a469d6294b4ca1bd0ee35a16c90628ecf4bbaf60755b8db4c99a
python "$study/replay.py" runtime benchmarks/maze-next-floor
python "$study/test_shortage.py" runtime benchmarks/maze-next-floor -v
```
