# Counting digs and buildings during Cavebots practice

In two ten-minute games the old recorder counted 41 digs and nine buildings. A review of the delivered inputs and matching game pictures found 46 digs and ten buildings in each. On one frame the game displayed 18 stone. The recorder read 10. After the smelter purchase the screen showed 13, so the recorder missed the five-stone debit. [See the before and after pictures](../cave-counter-reuse/smelter-confirmation.png).

The excavation and construction recorders now share the digit reader previously checked against the game images. A dig needs two successive pictures with a changed tile and a higher balance after a delivered click. A building needs a pictured offer, the accepted Q action and the exact debit. Every intervening wait needs its own valid receipt. [Practice changes](practice.patch) · [Counter reader](cave_practice_digits.py).

## Fresh games

| Practice host | Game time | Confirmed digs | Confirmed buildings | Same moves and pictures as the earlier run |
| --- | ---: | ---: | ---: | ---: |
| Mac | 10 minutes | 46 | 10 | 2,999 of 2,999 |
| Linux VM | 1 minute | 3 | 2 | 149 of 149 earlier turns |

The Mac recorder recovered all five missing dig confirmations and the smelter purchase. On Linux the new run produced 299 observations. Both hosts used the selected notebook with SHA-256 `c0e60bc61da8019c0439771dec8b14a345e7a92316f065451f841488afed65e8`. The reported counts come from local organizer practice. [Mac receipt](mac/practice.json) · [Linux receipt](linux/practice.json).

## Reproduce the checks

From the repository root, with Python 3.11 or later and Pillow installed, run the following commands.

```sh
python3 benchmarks/cave-practice-readback/archive.py
python3 benchmarks/cave-practice-readback/exercise_purchase.py
python3 benchmarks/cave-practice-readback/check.py
```

The first command reads the digit masks from 35,952 fields across four games and checks both earlier ten-minute records. It also checks the 53 labeled counter images and 16 Linux holdout images. The reader got 47 of 53 labels right, returned unknown on four and misread two. [Archive results](archive-results.json).

The second command uses the original offer and debit JPEGs and the hash-matched intermediate counter crop. The seven negative controls remove evidence, change the balance or break a delivery receipt. Each must withhold purchase credit. The public replay uses the production receipt method and decodes the two full pictures with Pillow. Passing a local contest practice checkout as an argument additionally verifies the installed methods and uses the ordinary practice image path. [Purchase controls](purchase-controls.json).

The third command reads the original journals from fresh saved-notebook practice. The Mac run is compared with the previous ten-minute Mac trial. The Linux run is compared with the 149 turns available from the previous Linux circuit. The journal preserves the game frame, original JPEG hash, selected move and receipt for each turn. [Mac journal](mac/turns.jsonl.gz) · [Linux journal](linux/turns.jsonl.gz) · [Fresh results](results.json).

A longer Linux attempt requested 210 game seconds. Its software renderer reached 123.85 seconds within the gateway allowance. The run exited incomplete. [Gateway wall-time receipt](linux-wall-limit.json).
