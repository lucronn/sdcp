# Cavebots dig receipts

A click asks the robot to dig. Travel can take several seconds. To count an excavation, this checker follows the game pictures until the next input. The clicked rock must change and the stone balance must rise on two consecutive observations. One good reading on its own stays ambiguous. A rejection needs two pictures of the same rock with the game’s “Unreachable block” warning.

![The original game pictures for frame 3816 show 17 stone at the click, then 18 twice after the iron appears.](one-dig.png)

The old counter mistook the last digit of this 18 for a zero. The same shape appeared in two other balances. A second text reader, Apple Vision, independently read the stone amount in all twelve pictures from four recovered excavations. The full-size JPEGs match the original frame hashes in the historical click log. [Originals and OCR](originals) · [All 115 historical Mac clicks](historical-mac/clicks.csv) · [Separate Linux run](historical-linux/clicks.csv)

### Check the evidence

Install Pillow and run `python verify_study.py --historical` from this directory. It rebuilds every historical click result from the stored pixels and checks the original JPEGs. `python check.py historical-mac` runs just the Mac audit.

Each run contains a compressed record of every decision, its preceding input receipt and its source picture’s SHA-256. The ZIP stores deduplicated RGB crops of the clicked tile, resource counter and warning. The historical Linux archive lacks some warning pictures. Each row in the CSV lists exactly which frames lacked that evidence. A new input ends attribution after examining the picture delivered with that input.

For fresh practices the checker also reads the pictured construction offer, checks the three resource balances and follows the accepted purchase until the stone balance falls by the displayed recipe’s known cost, five or six. Both readers are scored on the same observations. [Pixel reader](pixels.py) · [Receipt checker](check.py)

The narrow digit correction uses one alternate eight from Mac frame 3848. In a separate set of 16 labeled Linux resource counters, both readers got 14 right. The Linux sample contained no example of the new eight shape. An iron balance of 9 still read as 8, and 28 still read as 20. The original high-resolution crops are beside the exact inputs used by the reader. [Linux digit check](digit-check)
