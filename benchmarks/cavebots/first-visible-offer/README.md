# Buying the same generator

On the March Cavebots map both players moved the pointer to the same building site at **15.8 seconds**. The game showed a generator for one iron and six stone. At 16.0 seconds both saw exactly the same picture. The selected notebook waited. The trial had two consecutive pictures with the same offer and an acknowledgment that the pointer move had landed. It pressed Q. [Watch both games at quarter speed](https://lucronn.github.io/sdcp/#replay-a0b3307b4f4bf3ff) · [Frozen test](protocol.md) · [Notebook change](reader.patch)

| March practice game on Mac | Q pressed | First picture confirming payment | Stone before → after | Blocks excavated | Buildings bought |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selected | 16.6 s | 17.0 s | 8 → 2 | 11 | 1 |
| First visible offer | 16.0 s | 16.4 s | 8 → 2 | 11 | 1 |

Both games lasted 30 seconds. Each player answered all 149 decisions and had 148 confirmed prior inputs. The first different decision was frame 320. The first different decision picture arrived on frame 328. The same-site payment was 0.60 seconds earlier. Both showed 29 seconds of continuous battle and the organizer recorded 0.0 with no raw score. [March timings and verified photo digests](mac-march.json) · [All 999 installed tests](tests.txt) · [Ubuntu comparison](https://github.com/lucronn/sdcp/actions/runs/52037361194)

The film shows 15 decision pictures from each game. Each picture is held for 0.8 seconds, giving quarter-speed playback. The stone counter comes directly from that picture. The Q and payment captions use the original input and debit receipts. [Frame list](film-inputs.json) · [Film generator](film.py)

The pointer move ran on frame 317. The independently restored pictures on frames 319 and 320 contained the same site, power recipe and balances in both games. [Two original picture hashes and move receipt](decision.json) · [Recheck both pictures](decision.py)

On two older ten-minute games, the selected player approached 189 sites. Looking only at the pictures and receipts available at each first decision, the trial found 10 early offers. The selected player went on to pay for all 10, each time three decisions later. The original player made 25 purchases in total. This check reproduced all 5,998 original moves and measured when the new reader could see the offer. Only the live comparisons measure the effect of spending earlier. [Every site visit](recorded-offers.json) · [Replay the check](recorded_offers.py)

On the fresh April Mac map, both players chose the same iron block after their first purchase. They then dug different robot blocks. The selected player paid for its next generator 7.4 seconds after paying for the first. The trial took 23.2 seconds between those payments. [Sequence of actual dig orders](mac-april-orders.json)

## Two fresh maps on Mac and Ubuntu

Both machines produced the outcomes below. Every player spent 89 seconds continuously in battle on the 90-second maps. Every Q press had a confirmed payment. On April the first generator arrived 0.6 seconds earlier. The trial finished four excavations and one building behind. On May the first purchase stayed at 30.8 seconds and the second payment moved from 71.4 to 70.8 seconds. Both miners ended May with two buildings and 19 excavations. [Mac games](mac-results.json) · [Ubuntu games](ubuntu-results.json) · [Registered criteria applied to each host](qualification.json)

| Fresh map | Selected blocks → trial | Selected buildings → trial | Earlier payment for the same building |
| --- | ---: | ---: | --- |
| April | 25 → 21 | 4 → 3 | First generator, 19.8 → 19.2 s |
| May | 19 → 19 | 2 → 2 | Second generator, 71.4 → 70.8 s |

The trial missed the gameplay target on both machines. The selected practice notebook is still `nearby-cave-dig`. Together the two players answered all 4,188 scheduled decisions across the 12 games. The organizer recorded 0.0 in each practice row and supplied no raw score. [Selected practice release](https://github.com/lucronn/sdcp/releases/tag/nearby-cave-dig) · [Experimental notebook and evidence](https://github.com/lucronn/sdcp/releases/tag/first-visible-cave-offer)

## Reproduce the games

Use Python 3.12 with the [pinned public organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Chromium, libjpeg, a C compiler and Zstandard. The native runner downloads the previous release and the public game kit, rebuilds the candidate, runs its installed suite and plays all three pairs. Pass an empty output location.

```sh
study=benchmarks/cavebots/first-visible-offer
python "$study/native.py" /tmp/cave-offer
python "$study/score.py" /tmp/cave-offer/april/selected /tmp/cave-offer/april/trial /tmp/cave-offer/selected/source april
python "$study/recheck.py" /tmp/cave-offer/april/trial /tmp/cave-offer/trial/installed /tmp/cave-offer/selected/kit
python "$study/qualify.py" "$study"
```

The replay checker reserializes every prediction request, compares it with the gateway's recorded digest, and runs the installed notebook code on those pictures to reproduce each control. The scoring check separately rereads the site, recipe and stone counters from the original offer and payment images.

Each Ubuntu archive in the experimental release contains separate `selected/` and `trial/` directories with the original pictures and request and control ledgers. The Mac archives retain the ledgers, photographed outcomes and a clip around the first Q. Extract `march-mac-receipts.tar.zst` and pass the extracted directory and a destination MP4 to `film.py` to render the comparison. [Archive sizes and SHA-256 digests](archives.json) · [Ubuntu wire and control replay counts](native-replay.json)
