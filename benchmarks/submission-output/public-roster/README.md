# Checking the full public contest run

The stock organizer gives each of its four public games ten minutes. The Linux rehearsal now accepts `--public-roster` to run that schedule with one selected notebook. Both ordinary save layouts run first. The original rehearsal command plays its 30-second race. [Organizer registry](games.json) · [Full-run protocol and progress](https://github.com/lucronn/sdcp/issues/49)

## One error the gateway accepted

I gave a separate copy of the selected player one error on its first maze decision. Both notebooks saw the same opening picture. The selected notebook pressed Space. The SDK caught the exception in the test copy and sent a legal skip. Both games returned **29 replies with zero refused or dropped controls**. The player log recorded one callback error in the test copy. It reached its first point a turn later, at 3.8 seconds. [Two original game reports and pictures](callback/) · [Reproduce the two readings](callback_check.py)

![Both maze players at 3.6 seconds, with the printed scores of one and zero](callback/two-replies.png)

The Mac practice runner also flagged the test player’s callback error and exited after writing its original files. An earlier calibration notebook waited at the title screen for all 29 turns and the practice runner rejected that run for lack of a visible maze score. The paired test above used the selected player and a copy that resumed its ordinary play after the one error. The player logs retain the SDK lines with local directory names shortened. [Test notebook builder](fixture.py) · [Audited turns and pictured scores](callback/verified.json)

Run `python ../submission_output.py submission.parquet --registry games.json --participant-log participant/process.log` on the gateway output. The report checks each game against the independent registry and counts the error headers the stock player server prints. Incomplete reports print their evidence and return a nonzero exit status. Use `python callback_check.py` with Pillow and Polars for the two short games.
