# Reading the Linux flag

On board F, the previous candidate stopped after 11 safe squares. The revised Linux player opened **80 of 80**, placed all 20 flags and reached **YOU WIN! at 51.7 seconds**. All 299 controls addressed the same visible targets at the same times as the earlier Mac win. Nineteen flag-button clicks landed at different pixel coordinates because the artwork moved. [Watch the two Linux runs](linux-flags.mp4) · [Jump to the win](linux-flags.mp4#t=5.2) · [Cross-host controls](transfer.json)

I froze the revision before testing **four more unseen boards** on native x86-64 Ubuntu. The public release and the revision opened the same number of safe squares on all four. On J the release stopped with all 80 open. The revision marked the 20 remaining mines and the game displayed **YOU WIN! at 49.9 seconds**. Neither player won K, L or M. Every game delivered all 299 scheduled decisions, every post-opening square click was supported by the pictured clues, and every click had a visible response. The practice organizer returned an empty raw score and saved zero throughout. [Fresh win on J](linux-flags.mp4#t=13.1) · [Original win picture](linux/j/trial/finish.jpg) · [Checked measurements](results.json) · [Registered study](https://github.com/lucronn/sdcp/issues/106)

| Fresh board | Safe squares, release | Safe squares, revision | Final flags, release → revision | Win message |
| --- | ---: | ---: | ---: | --- |
| [J](linux/j/) | 80 | 80 | 0 → 20 | Revision at 49.9 s |
| [K](linux/k/) | 49 | 49 | 1 → 3 | Neither |
| [L](linux/l/) | 1 | 1 | 1 → 3 | Neither |
| [M](linux/m/) | 1 | 1 | 1 → 3 | Neither |

On three earlier Linux boards the flag started five pixels below the top of its square. The old reader required six. For a near-edge mark, the revision compares the shape of the red pixels with the pennant on the button in the same picture. It still checks the accepted click and the next game picture before treating a square as marked. [Three measured flags](flag-check.json) · [Player source](minefield.py) · [Photos behind the diagnosis](../pennant/) · [520 source tests](source-suite.txt)

The [Linux game archives](linux/) retain the first attempts, host records, input receipts, organizer scores and original JPEGs. The four unseen pairs and the repeat of known F are reported separately. Each runner used Chromium 148.0.7778.96 on Ubuntu 24.04 x86-64. [Live workflow](https://github.com/lucronn/sdcp/actions/runs/50943183622) · [Exact notebook and fixture](frozen.json)

## Download and release checks

The selected contest notebook is available with its rebuildable source. On Off Line, Blarglike, CaveBots and Asteroid Capitalist, all **596 controls and game pictures** matched the preceding public release. A separate x86-64 Linux runner rebuilt the candidate from the packaged source, played board F, and matched all **299 controls and pictures** from the first Linux run. The win appeared again at 51.7 game seconds. Both packaged and installed source passed 520 tests. [Download the notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-flags) · [Stock-game comparison](stock.json) · [Packaged repeat and cameras](packaged-repeat/) · [Independent Linux repeat](https://github.com/lucronn/sdcp/actions/runs/50943974420) · [Selection record](selection.json)

## Reproduce the comparison

Install the [picture-checking dependencies](../visible-help/README.md#reproduce-it) with Python 3.12 and FFmpeg. Run these from this directory.

```sh
python rebuild.py
python flag_check.py
python results.py
python transfer.py
python movie.py --check
python verify_choice.py
```

The checker uses independently read pictures of the artwork and printed endings. It verifies the original notebooks and seeds, clean input receipts, revealed squares, flags and the practice score saved by the organizer. The video check compares 34 regions of the encoded film with the two original cameras. [Additional Linux witness](readings.json) · [Game verifier](results.py) · [Film record](film.json)
