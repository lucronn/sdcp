# Remember the light that disappeared

Two authors' Simon games show just one new flash per round. To clear round four, a player has to click the three pads it saw earlier and then the new one. On both comparison boards the released SDCP player pressed Start and stayed at Level 1. The experimental player reached **Level 8 in 30 seconds** on both. [Watch 14 seconds on the same clock](../../../media/practice-demos/one-new-light/remember-the-whole-pattern.mp4) · [See the test frozen before either comparison](https://github.com/lucronn/sdcp/commit/ecf54a434786fdb67ef2f5caa65a288f2fcc9aca)

| 30 seconds per player | Released rounds completed | Experimental rounds completed | Accepted trial clicks |
| --- | ---: | ---: | ---: |
| Development board | 0 | 7 | 36 |
| Fresh sequence and viewport | 0 | 7 | 36 |
| Second author's game | 0 | 7 | 28 |

![Level headings directly cropped from the three cameras](counters.png)

The player learns the four pad locations and their resting colors from the opening picture. It remembers a new cue when exactly one pad changes and returns to its resting color. After sending each click, it waits for the organizer's acknowledgment and checks that the clicked pad visibly responded and settled. This keeps its own clicks out of the remembered sequence. This memory route requires a documented start command. Conflicting flashes, a break in the camera sequence or a rejected input stop further answers. [Changes to the released player](player.patch) · [Targeted tests](test_added_light.py)

Both notebooks received the same investigator-written instructions explaining the one-new-flash rule and the keyboard start. The two games share Simon mechanics and come from different authors. The test covers this rule and two independent implementations on a Mac. The earlier same-model racing comparison measures a separate question about the cost of sending a screenshot to a model. [Upstream sources and staging](stage_game.py) · [Exact instructions and acceptance criteria](registration.md) · [Same-GPT comparison](https://lucronn.github.io/sdcp/road-test/)

## What the camera and receipts showed

Each pair had identical opening pictures and seeds. Each game delivered 596 consecutive camera frames and all 149 scheduled decisions. The scorer independently located the pads in the full-resolution opening, measured each flash, read the heading crops above, and checked the acknowledged clicks against the entire sequence. A round counts only when the new level remains visible for at least two frames. The fresh player had already supplied eight correct clicks in its eighth round at the cutoff. The second author's board had just received a request for its first click of round eight. The camera didn't deliver its acknowledgment. Both count as seven completed rounds. [Every cue, click location and level change](results.json) · [Independent scorer](score.py)

I also ran the earlier full-sequence wheel for a minute. The experimental notebook reproduced all 299 decisions, all 1,196 camera frames and the selected player’s 11 completed rounds. The experimental notebook has not been scored in the contest. [Regression and paired results](results.json)

## What the desktop stack saw between pictures

I replayed the two new trial recordings through the existing SDCP guest watch and host verifier. I selected a 16 × 16 square at the center of each of the four pads, then split the first 29 seconds into one-second windows. Across 232 selections, **54 looked identical at both ends even though the pad changed and returned in between**. SDCP reported when the change and return happened in each one. Every reported outcome agreed with an independent comparison of all the original pixels. The guest read the pixels locally and sent zero image bytes. This was a separate playback test with the production desktop code. The live contest player used the organizer's camera. [All 232 guest and host receipts](desktop-receipts.json) · [Repeat the comparison](desktop_watch.py) · [Original desktop implementation](../../desktop-demos/selected-pixel-return/)

## Selected for contest practice

The Ubuntu comparison also went from zero rounds to seven on each board. Both downloads agreed on all 596 controls and decision-time pictures in the four standard games on each host. Both ordinary Ubuntu saves passed, and Kaggle completed a private save. I selected this notebook for contest practice. [Native Ubuntu cameras, timing difference and complete qualification](selection/) · [Selected notebook](https://github.com/lucronn/sdcp/releases/download/one-new-light/sdcp-contest.ipynb)

## Reproduce

Download the four evidence archives and extract them into one directory. Their file names and hashes are in [archives.json](archives.json). Run the following from this directory with Python and Pillow. The desktop checker uses saved receipts by default. Supply a development checkout with its normal dependencies to run the guest and host again.

```sh
python report.py /path/to/records
python desktop_watch.py /path/to/records
python desktop_watch.py /path/to/records --sdcp /path/to/sdcp
python film.py /path/to/records /tmp/remember-the-whole-pattern.mp4
```

The saved trial was rebuilt from the selected public source with six native helpers. Its installed suite passed all 823 tests. To rebuild, use the repository's release packager from the publishing root with the selected source archive, an organizer kit, and an empty output path.

```sh
python benchmarks/racing-health/racing-side-clearance/release_package.py \
  /path/to/selected/practice-source.tar.gz /path/to/kit /tmp/one-new-light \
  --study benchmarks/four-color-memory/one-new-light --patch player.patch --tests test_added_light.py
```

[Download the source, experimental notebook and original camera records](https://github.com/lucronn/sdcp/releases/tag/one-new-light) · [Build hashes and test count](package.json) · [Public issue](https://github.com/lucronn/sdcp/issues/206)
