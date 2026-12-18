# Cavebots dig receipts

A click asks the robot to dig. Travel can take several seconds. To count an excavation, this checker follows the game pictures until the next input. The clicked rock must change and the stone balance must rise on two consecutive observations. One good reading on its own stays ambiguous. A rejection needs two pictures of the same rock with the game’s “Unreachable block” warning.

### Three ten-minute tests

| Ten minutes on the same cave | Verified digs | Verified buildings | Ambiguous clicks |
| --- | ---: | ---: | ---: |
| Previous notebook | 40 | 9 | 53 |
| Wait one picture | 68 | 5 | 5 |
| Wait and fix the stone counter | 90 | 8 | 4 |

I kept the previous notebook. Both trials verified more digs, but neither matched its 9 buildings.

Waiting for the second picture raised verified digs from **40 to 68** and reduced ambiguous clicks from **53 to 5**. Construction fell from **9 buildings to 5**. Both notebooks saw all 2,999 scheduled pictures. At 4.8 seconds both saw the first rock change. The old policy clicked another rock. The trial waited 0.2 game seconds and then had two readings for the first dig. [Baseline receipts](before/clicks.csv) · [Trial receipts](candidate/clicks.csv) · [Opening pictures](comparison-pictures)

At 4 minutes 10.6 seconds, the trial was looking at a smelter offer that cost three energy. It had one energy in the previous picture and five in this one. It clicked another tile. The four original pictures show the offer, balance and timing for a follow-up test. [Offer and receipts](later-offer)

I replayed the same controller locally on the saved pictures. All 1,253 decisions matched through the missed offer. At 247.0 seconds it had scheduled its next look at that site for 253.0 seconds. The visible refill arrived 2.4 seconds before that timer expired. [Controller state](later-offer/inspection.json) · [Follow-up experiment](https://github.com/lucronn/sdcp/issues/7)

With the counter fix, the live notebook saw stone rise from 17 to 18 in a different dig. Without the fix it read 17, 10, 10. The corrected notebook could verify the dig and issue a new input **five game seconds earlier** at that point. Both policies had received identical pictures and made identical moves up to this decision. [The three original pictures](changed-counter)

![The original game pictures for frame 3816 show 17 stone at the click, then 18 twice after the iron appears.](one-dig.png)

The old counter mistook the last digit of this 18 for a zero. The same shape appeared in two other balances. A second text reader, Apple Vision, independently read the stone amount in all twelve pictures from four recovered excavations. The full-size JPEGs match the original frame hashes in the historical click log. [Originals and OCR](originals) · [All 115 historical Mac clicks](historical-mac/clicks.csv) · [Separate Linux run](historical-linux/clicks.csv)

### Check the evidence

Install Pillow and run `python verify_study.py` from this directory. It rebuilds all five click ledgers from the stored pixels, checks the original JPEGs and repeats the notebook selection. Use `--historical` for just the two archived runs. `python check.py historical-mac` runs just the Mac audit.

Each run contains a compressed record of every decision, its preceding input receipt and its source picture’s SHA-256. The ZIP stores deduplicated RGB crops of the clicked tile, resource counter and warning. The historical Linux archive lacks some warning pictures. Each row in the CSV lists exactly which frames lacked that evidence. A new input ends attribution after examining the picture delivered with that input.

For fresh practices the checker also reads the pictured construction offer, checks the three resource balances and follows the accepted purchase until the stone balance falls by the displayed recipe’s known cost, five or six. Both readers are scored on the same observations. [Pixel reader](pixels.py) · [Receipt checker](check.py)

The narrow digit correction uses one alternate eight from Mac frame 3848. In a separate set of 16 labeled Linux resource counters, both readers got 14 right. The Linux sample contained no example of the new eight shape. An iron balance of 9 still read as 8, and 28 still read as 20. The original high-resolution crops are beside the exact inputs used by the reader. [Linux digit check](digit-check)
