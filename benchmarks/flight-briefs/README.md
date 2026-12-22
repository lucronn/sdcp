# Flying after the instructions change

I changed the wording the notebook gets before playing Asteroid Capitalist. On Mac, the previous notebook earned $40 with either rewrite. The revision earned $540 and $590. [Watch the first Mac flight](anonymous-flight.mp4) · [Jump to Linux](anonymous-flight.mp4#t=29.8) · [See the results](anonymous-flight.mp4#t=60)

| Instructions and machine | Previous notebook | Revised notebook |
| --- | ---: | ---: |
| First wording, Mac | $40 | $540 |
| Second wording, Mac | $40 | $590 |
| Second wording, Linux | Stayed on the menu | $560 |

The two versions played for 30 seconds with the same seed in each pair. The Linux comparison used the same seed and wording as the second Mac comparison. Every run answered all 149 scheduled turns. All 596 pictures from the previous Linux notebook showed the menu, so its balance is unobserved. The practice organizer wrote 0.0 for each game. The dollar amounts above came from the game's display. [Per-game readings and input comparisons](results.json) · [Native Linux run](https://github.com/lucronn/sdcp/actions/runs/50948282897)

## What changed

The old flight policy expected particular words for flying, movement and aiming. Both rewrites gave it the same controls a player would use. On Mac it got into the game but never asked to hold the fire button. The revision checked the written movement and pointer controls, then looked for the outlined menu button or green life icons before using its flight policy. It asked to hold the button on 138 of 149 turns in each Mac flight. [Policy change](agent.py.patch) · [Exact instructions](cases.json)

Hiding the game name in the organizer's metadata had no effect by itself. With the original prose, the previous notebook repeated all 149 earlier pictures and controls and earned $540. The normal game title was still visible on the menu in every condition. The revision also reproduced that same flight with the first rewrite. It declined the flight policy on all 32 pictures from four other games under each rewrite and on three conflicting instructions over the real flight menu. [Comparison registered before play](https://github.com/lucronn/sdcp/issues/107) · [Negative controls](negative.json)

I released the revision after it matched every decision picture, control and observed score in the four standard games. The packaged notebook repeated the second Mac flight at $590, with all 149 controls and all 596 game pictures identical. The rebuilt package and the installed source each passed 523 tests. [Four-game check](stock.json) · [Packaged repeat](packaged-repeat.json) · [Installed test run](installed-tests.txt) · [Selection record](selection.json)

## Repeat the checks

Download and extract the original flight archive and the practice source from the release. The source package contains the notebook builder and the practice score reader. With Pillow and Polars installed, run these commands from the repository root. The first check reads the cash and lives from the original decision pictures, checks every JPEG digest and verifies the input receipts and organizer output. [Original pictures and receipts](https://github.com/lucronn/sdcp/releases/download/pictured-flight-briefs/anonymous-flights.tar.gz) · [Archive checksum](evidence.json) · [Released notebook and practice source](https://github.com/lucronn/sdcp/releases/tag/pictured-flight-briefs)

```sh
mkdir practice-source
tar -xzf practice-source.tar.gz -C practice-source
tar -xzf anonymous-flights.tar.gz
python benchmarks/flight-briefs/audit.py anonymous-flights practice-source
python benchmarks/flight-briefs/film.py anonymous-flights flight.mp4
```
