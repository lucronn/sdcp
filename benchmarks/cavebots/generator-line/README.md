# Reading the generator price

On the April Cavebots map an affordable generator sat beside the miner. At 62.8 seconds both players saw “[Q] Generator – 1 iron / 6 stone” and had one iron and 23 stone. The original three-letter reader missed the label and ordered a dig. The revised notebook read the full price and pressed Q. The game delivered the key on frame 1257. At 63.2 seconds the HUD showed **17 stone**. [Play the 13.6-second comparison](https://lucronn.github.io/sdcp/#replay-56ee9e6edd7afd22) · [Previously missed offer](../first-visible-offer/opening/site-pictures/visit-1240.jpg)

The two April notebooks had the same later-only purchase timing. Only the ordinary scheduled inspection changed. The new reader compares the printed Q key, generator name, price, units and intervening spaces against one earlier paid offer. All characters must fit at a common position. Existing short-label matches, resource checks and the stone-debit confirmation still apply. The separate shipping-policy experiment starts from `nearby-cave-dig`. [Reader](reader.py) · [Build the two notebooks](build.py) · [Registered comparison](protocol.md)

The fix accepted the four photographed misses at one site. It rejected all three smelter offers and all 15 altered or ineligible examples, including a different key, changed prices, clipped text and a blank screen. On two older ten-minute games the selected policy reproduced all **5,998 original controls**. The fallback read 53 generator offers that the short reader missed, across ten site-and-map pairs. All 53 pictures showed the same printed Q price. The full-line reader returned zero matches at 234 robot inspections. These are observations on the original courses; their purchases are measured separately in live games. [All camera readings](history.json) · [First 27 price lines](lines-0.png) · [Remaining 26](lines-27.png) · [Changed-price tests](reader-checks.json)

The April repair finished with **four paid buildings and 26 excavations**. Its original timing-matched parent bought **two buildings and dug 27 blocks**. The extra purchase at the missed site cost six stone, as did a subsequent generator at another site. Every Q in this pair had a matching payment. The organizer returned 0.0 and no raw score in both practice games. [Original offer and payment frames](april-payment.json)

## A full battle on the earlier map

The August map was chosen because an older recording had 45 newly legible offers. The selected notebook reproduced all 2,999 actions and all 2,999 decision pictures from that recording. Its opponent used the same notebook with the full-price fallback. At 26.2 seconds the trial pressed Q where the selected miner ordered a dig. The game delivered Q on frame 525. At 26.6 seconds its six stone were gone. The trial finished with **120 excavations to 94**, **ten exact-debit purchases each**, and the same 599 seconds of continuous battle. [Full-length protocol](full-length.md)

At 441.4 seconds the trial ordered a smelter for three energy, two iron and five stone. By 441.8 seconds the same hover read “Smelter [HP: 100%]”. Stone fell from 58 to 54. The registered five-stone test leaves this eleventh order unconfirmed. All five before-and-after smelter pairs across the two notebooks show the new building and its health. Four have the exact five-stone debit. [Read the five pairs](smelter-pictures.png) · [Original image hashes and inventories](smelter-pictures.json)

## Independent 90-second maps

On July and August, the revised and selected notebooks returned all 449 moves identically on each host. In April, Ubuntu repeated the repair at 63.2 seconds and the trade of one excavation for two buildings. All six Ubuntu games returned 449 decisions and 448 prior action receipts apiece. The independently built candidate passed 994 tests. [Ubuntu game results](ubuntu-results.json) · [Native build and six games](https://github.com/lucronn/sdcp/actions/runs/52042874595) · [Test output](ubuntu-tests.txt)

| Map and host | Selected buildings / digs | Revised buildings / digs |
| --- | ---: | ---: |
| July, Mac | 3 / 17 | 3 / 17 |
| July, Ubuntu | 2 / 18 | 2 / 18 |
| August, Mac and Ubuntu | 2 / 16 | 2 / 16 |

The July totals differed between hosts. Within each host the two July notebooks received identical decision pictures and chose identical moves. Neither fresh map cleared the registered improvement threshold, so the selected practice download remains `nearby-cave-dig`.

## Repeated games and missing decisions

After a Mac restart cleared the temporary RAM disk, I repeated the six short games and both ten-minute August games on persistent storage. The original scorecards survived. All eight repeated outcomes matched, and all 37 orders occurred at the same decision and had the same original offer-picture hash. Five Q deliveries landed on a different intervening frame. Both ten-minute miners answered all 2,999 decisions and had 2,998 confirmed prior replies. [Repeat comparison](repeated-games.json)

The first ten-minute September trial missed the decision at **97.8 seconds**. The organizer counted zero errors, refusals and dropped replies. Comparing the ledger with the expected game clock found 2,998 decisions out of 2,999. I excluded that attempt. [Incomplete game record](september-first-attempt.json) · [Fresh-map protocol](fresh-full-map.md)

### What the Mac clock recorded

On the repeated September trial a different turn was missing, at **410.4 seconds**. Both attempts had 2,998 of the required 2,999 decisions. For the affected replies, **139 ms** and **128 ms** elapsed between the gateway preparing the request and the participant starting its callback. The callbacks themselves took **0.022 ms** and **0.020 ms**. Neither trial qualifies for a paired comparison under the registered clock requirement. The selected notebook completed its September game with 58 excavations, nine exact-debit buildings and a longest continuous battle of 462.2 seconds. [Timing breakdown](mac-september-timing.png) · [Clocks and successful receipts](mac-september-clocks.json) · [Selected game](mac-september-selected.json) · [Eight complete paired Mac games](mac-results.json)

The Ubuntu software renderer reached 394.55 of 600 game seconds before the organizer's wall-clock cutoff. It delivered all 1,972 decision points it reached. The second notebook never started. Neither host supplied a complete September pair. The selected release stays at `nearby-cave-dig`. [Ubuntu clock and official row](ubuntu-september-clocks.json) · [Both-host comparison](qualification.json) · [Mac comparison](mac-qualification.json)

## Reproduce

The prerelease contains the two experimental notebooks, the source that rebuilds the full-price notebook byte for byte, and the original game records. The selected notebook has a separate release. [Experimental files](https://github.com/lucronn/sdcp/releases/tag/full-generator-price) · [Selected download](https://github.com/lucronn/sdcp/releases/tag/nearby-cave-dig) · [Asset sizes and digests](archives.json)

From the public checkout, use Python 3.12 with the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Chromium, Zstandard and a C/C++ compiler with libjpeg development headers. To play the short comparisons from scratch, run `python benchmarks/cavebots/generator-line/native.py /tmp/generator-short`. The `--full-september` option plays the ten-minute pair. The long run requires a renderer fast enough to complete each game within the organizer's time limit.

To check the saved observations and receipts:

```sh
study=benchmarks/cavebots/generator-line
restore=benchmarks/cavebots/first-visible-offer/opening/receipts.py
trial_data=$(mktemp -d)
gh release download full-generator-price --repo lucronn/sdcp --dir "$trial_data"
mkdir "$trial_data/source"
tar -xzf "$trial_data/practice-source.tar.gz" -C "$trial_data/source"
python "$trial_data/source/build_submission.py" "$trial_data/from-source.ipynb"
cmp "$trial_data/from-source.ipynb" "$trial_data/sdcp-contest.ipynb"

python "$restore" restore "$trial_data/mac-short-games.tar.zst" "$trial_data/mac"
python "$restore" restore "$trial_data/mac-full-august.tar.zst" "$trial_data/mac"
python "$restore" restore "$trial_data/linux-games.tar.zst" "$trial_data/ubuntu"
python "$restore" restore "$trial_data/mac-september-incomplete.tar.zst" "$trial_data/first"
python "$restore" restore "$trial_data/mac-september-serial.tar.zst" "$trial_data/serial"

python "$study/verify.py" "$trial_data/mac" "$trial_data/source" "$study/packages.json" "$study/menu-transcriptions.json" --cases april july august full-august > "$trial_data/mac.json"
python "$study/verify.py" "$trial_data/ubuntu" "$trial_data/source" "$study/packages.json" "$study/menu-transcriptions.json" --cases april july august > "$trial_data/ubuntu.json"
python "$study/verify.py" "$trial_data/first" "$trial_data/source" "$study/packages.json" "$study/menu-transcriptions.json" --cases full-september --single-role selected > "$trial_data/selected.json"
cmp "$trial_data/mac.json" "$study/mac-results.json"
cmp "$trial_data/ubuntu.json" "$study/ubuntu-results.json"
cmp "$trial_data/selected.json" "$study/mac-september-selected.json"
python "$study/schedule.py" "$trial_data/first/full-september/trial" trial
python "$study/schedule.py" "$trial_data/serial/full-september/trial" trial
```
