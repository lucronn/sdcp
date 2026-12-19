# Start the flight decoder when the game needs it

The player clicked Play twice, then spent nine decisions steering. None of those eleven actions used an older picture. The selected notebook nevertheless started its background JPEG worker on the first click. The trial reads the current picture first until a decision actually needs the worker. From then on it uses the existing parallel decoder. [The small participant change](decoder.patch) · [Selection criteria recorded before timing](https://github.com/lucronn/sdcp/issues/22#issuecomment-7862256098)

## Mac replay

The trial reproduced all 295 complete organizer actions from the two recorded games. Across seven alternating pairs, the two title clicks used **46.41% less process CPU**. Elapsed time through the first ten decisions fell **9.22%**. Each comparison used the same frozen inputs and counted outstanding decoder work in process CPU. Twenty-seven existing flight tests also passed. [Paired results](mac-summary.json) · [All timing samples](mac.json) · [Native test output](mac-existing.txt)

The first action that needed the older picture came on frame 48, at 2.4 game seconds. In a separate measurement I let the previous decoder job finish between calls. The selected player queued twelve jobs through frame 48, the trial one. Starting the worker on that turn cost time. On the Mac recording the callback took 2.64 ms instead of 1.20 ms. On the Linux recording played back on the Mac it took 2.30 ms instead of 1.34 ms. [Complete first-use timings](first-use-mac.json)

Both versions were rebuilt from the frozen notebook. The input archive contains the actual tool lists, action receipts and JPEG strips from both recorded practice games. Run `python check.py mac` to reproduce the summary from the archived clocks and actions. Run `python paired.py HOST PARENT_RUNTIME TRIAL_RUNTIME ORGANIZER INPUTS` and `python first_use.py` with the same arguments to rerun native timing. The [shared notebook builder](../racing-reserve/build.py) takes this folder as `--evidence` and `--patch decoder.patch`. [Frozen identities](identity.json) · [Original observation archive](https://github.com/lucronn/sdcp/releases/download/flight-decode-inputs/flight-decode-inputs.tar.gz)

## Linux replay

On the Debian VM the same change reproduced all 295 actions and passed 27 existing flight tests. The two title clicks used **48.16% less process CPU** across seven paired native runs. Elapsed time through ten decisions fell **43.00%**. On the first action that used the older picture, starting its worker took the callback from 2.82 to 3.50 ms on the Mac recording and from 2.89 to 3.26 ms on the Linux recording. Both hosts met the registered replay thresholds. [Linux timing summary](linux-summary.json) · [Seven pairs](linux.json) · [First-use timings](first-use-linux.json) · [Test output](linux-existing.txt)

## Fresh saved-notebook flights

On each host the selected notebook and the trial got the same 149 pictures and issued the same 149 controls. They both earned 540 game dollars on Mac and 550 on Linux. All four games delivered every turn with zero errors, refusals, drops or replacements. The first complete Play round trip took 7.04 ms for the selected notebook and 14.99 ms for the trial on Mac. On Linux it took 25.89 and 42.99 ms. I kept the selected notebook. The CPU savings repeated on both hosts, and the live measurements showed a slower first click for the trial on both. [Mac comparison](live-mac.json) · [Linux comparison](live-linux.json) · [All four original organizer receipts and journals](live/)
