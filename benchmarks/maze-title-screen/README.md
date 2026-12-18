# Starting the maze without reading 600 tiles

The first Blarglike picture says “Press Any Key to Begin!” The selected agent reads every tile before it presses Space. The trial checks two pieces of printed text in a quarter-size grayscale JPEG. If either is missing, it runs the usual reader. The shortcut is available only on the first scheduled picture of a fresh maze. [Participant change](candidate.patch) · [Original game pictures](pictures)

![The game title screen with two outlined regions, followed by readable enlargements of the creator credit and start instruction.](opening.png)

## What changed in live practice

Each notebook played March 11 and February 14 for 30 game seconds on each host. I held February out when choosing the two regions. In all four pairs, the two participants saw the same 149 JPEGs in the same order and returned the same controls. March scored 32 points and February scored 36 on both machines. Those scores come from the maze HUD. The local organizer gateway wrote 0.0 to its score rows. [Eight game receipts and all 1,192 observations](games) · [Verified comparisons](results.json)

| First decision | Previous agent CPU | Trial agent CPU | Previous round trip | Trial round trip |
| --- | ---: | ---: | ---: | ---: |
| Mac, March | 23.4 ms | 6.6 ms | 42.5 ms | 14.5 ms |
| Mac, February | 19.7 ms | 6.4 ms | 28.4 ms | 13.3 ms |
| Linux VM, March | 33.6 ms | 9.9 ms | 61.8 ms | 32.7 ms |
| Linux VM, February | 32.0 ms | 9.7 ms | 62.0 ms | 33.3 ms |

The Mac March game recorded Space on game frame 5 with the trial and frame 6 with the previous agent. The other three pairs recorded it on the same frame. All eight games delivered the next scheduled picture. Two earlier Linux games had missed it after a longer exchange that included time outside the participant. [Input receipts](results.json) · [Earlier timing investigation](https://github.com/lucronn/sdcp/issues/22#issuecomment-7841764029)

## Where the saving goes

I replayed the March pictures through the first arrow move on frame 64. Each pair used two fresh Python processes and the same 16 pictures. I alternated which notebook went first over nine pairs per host. Both participants made the same move on every picture. The trial delays the first full board read until the next picture. It made seven of nine complete sequences cheaper on each host. [Mac callback times](mac-replay.json.gz) · [Linux callback times](linux-replay.json.gz) · [Replay program](bench_opening.py)

| Median participant CPU | Mac, previous → trial | Linux VM, previous → trial |
| --- | ---: | ---: |
| First picture | 16.24 → 5.66 ms | 33.39 → 11.36 ms |
| Second picture | 6.35 → 13.63 ms | 12.54 → 26.62 ms |
| All 16 decisions | 133.55 → 132.08 ms | 278.30 → 268.70 ms |

Three archived opening dates matched the printed title. On 1,396 distinct playable-board JPEGs, the title reader rejected every one. Removing the credit alone or the start instruction alone also rejected the shortcut. The unchanged reader handled unsupported images, a later frame and an uncertain brief. [Optical checks](optics.json) · [Independent reader and original pictures](check_pictures.py)

I selected the new notebook on the Mac and the Linux VM. Each delivered all 296 scheduled turns across the four public practice games. The Mac passed 335 project tests and Linux passed 275 with the helpers built by the notebook. [Four-game selection decision](selection.json) · [Suite receipts](suites.json) · [Release thresholds set before the runs](https://github.com/lucronn/sdcp/issues/26)

Each host then played six seconds from its selected notebook link. All 29 pictures and moves matched that host’s earlier March trial, including the first arrow on frame 64. Rebuilding the editable Mac participant also reproduced the selected notebook byte for byte. [Installed games](installed.json) · [Registry receipts](registries.json)

## Reproduce the comparison

With Python and Pillow, run `python benchmarks/maze-title-screen/check_pictures.py` and `python benchmarks/maze-title-screen/check.py` from the repository root. The first reads the original JPEGs. The second joins the two notebook identities, dated pictures, actions, HUD peaks and per-callback CPU times. [Notebook identities](identity.json)

To rebuild the trial from the selected notebook, run the existing [notebook builder](../maze-stair-arrivals/reproduce/build_trial.py) with the contest project, a new output directory, and this study directory. To repeat the CPU comparison, pass `bench_opening.py` the two executed notebook directories, the organizer SDK directory, the selected March practice output, a JSON output path and `9`. The script checks each JPEG and action against the original practice journal.
