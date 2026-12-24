# Reading a button before the next game update

The old player shrank the whole screen twice to look for the requested words. On one Ubuntu recording it looked at “Easy Mode” for the entire game and never clicked. The new player looks for the shapes of buttons in a 320-pixel-wide picture, then reads the letters from the full-size pixels inside each button. Several readings must agree before it clicks. It uses only the organizer’s camera picture and requested mode. [Player change](reader.patch) · [Letter reader](button_print.py#L23) · [Earlier Ubuntu opening](../opening-check.json)

On the same wide Ubuntu Hard opening, the first click fell from **202 to 103 ms**. Both cameras ended at Level 8. The earlier player missed four frames, while the new one saw all 596 and earned seven verified rounds. On a separate 1600-pixel Mac menu the old reader skipped all 149 turns. The new reader clicked correctly in 75 ms and completed six rounds. [Watch both comparisons](../../../../../media/practice-demos/printed-menu-buttons/read-before-next-turn.mp4) · [Frames, clicks and levels](results-ubuntu.json)

| Four fresh games on each host | Mac | Ubuntu |
| --- | ---: | ---: |
| Previous median time to first reply | 109 ms | 149 ms |
| New median time to first reply | 80 ms | 107 ms |
| Previous games with at least three verified rounds | 3 of 4 | 1 of 4 |
| New games with at least three verified rounds | 4 of 4 | 3 of 4 |

Both notebooks played the same seed, opening pixels and 30-second clock for each pair. The installed practice selection also played all eight games and stayed at the menu in each. Timing includes replies that skipped. A round needs a photographed cue, acknowledged clicks, visible echoes and the following level. Any missing camera update leaves the entire game unscored. [Mac rounds and clocks](results-mac.json) · [Ubuntu rounds and clocks](results-ubuntu.json) · [Scoring code](measure_buttons.py)

On the Mac the trial scored 6, 7, 6 and 7 rounds. It also passed both wide repairs, withheld a second answer when the first color repeated, and sent zero inputs on the clipped board. Ubuntu missed the opening update on the fresh September Easy game, the earlier wide Easy game and the repeated-color game. The Ubuntu result missed the qualification threshold. [Criteria frozen before play](registration.md) · [Native Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51659093379) · [A second experiment on startup cost](first-turn/)

## Will it read other buttons?

I also timed just the lettering reader on the same eight saved Mac and Ubuntu menu requests, running both builds locally on the Mac. In 48 fresh processes per build the median first read fell from **32.9 to 13.3 ms**. Across 192 subsequent reads per build it fell from **25.1 to 4.7 ms**. The older reader returned no match on the original wide Ubuntu Easy picture. The revised reader located both pictured buttons on that opening. [All original answers, sample boxes and times](optics.json) · [Interleaved benchmark](optics.py)

I photographed nine new Chromium button pairs with different words, locations, sizes, spacing and colors. On the six cards with a valid answer, the previous reader found four and the revision found three. On the other three cards the old reader made two wrong selections. The revision withheld all three. It still missed both three-word requests and one two-word request. These are browser fixtures. [All nine original requests, bounds and answers](browser-cards.json) · [Fixture and independent bounds check](browser_cards.py) · [Original pictures](https://github.com/lucronn/sdcp/releases/download/printed-menu-buttons/browser-cards.tar.xz)

## Reproduce

On the organizer’s four standard games the candidate reproduced the selected player’s **596 controls and 596 decision-time pictures** on each host. The Mac comparison reused the previous experiment’s selected-player recording from the same machine and practice seed. Ubuntu ran both frozen downloads and exercised both save layouts. Each produced the expected one-row placeholder parquet. [Mac comparison](stock-mac.json) · [Original Mac baseline](https://github.com/lucronn/sdcp/releases/download/independent-memory-modes/mac-stock.tar.xz) · [Ubuntu comparison](stock-ubuntu.json) · [Ubuntu save receipts](stock-saves-ubuntu.json)

Download the Mac or Ubuntu game archives from the [experimental release](https://github.com/lucronn/sdcp/releases/tag/printed-menu-buttons) and extract that host’s games into one directory. Run `python measure_buttons.py RECORDINGS --host mac` or `--host ubuntu` here with Pillow. It checks the committed results. Each counted game needs 149 decisions and 596 consecutive frames. The archive also keeps incomplete attempts. [Notebook identities](builds.json) · [Original archive hashes](archives.json) · [Installed test results](installed-tests.txt)

The reader stores 1,040 small grayscale letter samples. To reproduce the reference, run `make_atlas.py` under Pillow 13.0.0 with the original variable Arimo font at its regular weight. The font file’s SHA-256 is `e43898b143ec826ac8cb4034816458a7047fbe0836558de2a1f8c6223ae3e0ca`. The decoded 203,840 reference bytes hash to `7a948970836a6c095820886b4edf52d101f12a3fd85535f96334ed5a46532976`. The frozen notebook includes the derived samples and works offline. [Reference builder](make_atlas.py) · [Original font blob](https://api.github.com/repos/google/fonts/git/blobs/428b8cb4539e4910832f64384b53ae73de91e423) · [Arimo license](OFL.txt)
