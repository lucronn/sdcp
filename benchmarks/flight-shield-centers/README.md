# Keeping sight of a shield through a passing streak

A passing streak made the old player discard a shield that was still visible. In a 90-second diagnostic, the trial recognized the shield twice and changed four steering decisions when replayed on the same pictures. The original one-pixel movement hypothesis changed zero destinations in 449 turns.

| 90-second flight | Installed dollars | Trial dollars | Installed ships | Trial ships |
|---|---:|---:|---:|---:|
| Seed 1384971149 | $1,610 | $1,740 | 1 | 3 |
| Seed 697465198 | $1,680 | $1,680 | 3 | 4 |
| **Total** | **$3,290** | **$3,420** | **4** | **7** |

The difference in confirmed game dollars was **+4.0%**. The two conditions were a gain of at least 3% and as many surviving ships in total. The trial passed the Mac comparison and advanced to a Linux repeat. The four scored games answered 1,796 of 1,796 turns with 0 recorded control or agent errors. These are practice earnings read from the game's HUD. The official gateway supplied no final score.

Seed 1384971149 had 122 identical opening pictures through the first different input at 24.4 s. Seed 697465198 had 382 identical opening pictures through the first different input at 76.4 s. The pilot was excluded from the score comparison. The two seeds were played with opposite arm orders on the Mac. Both frozen notebooks rebuilt byte for byte on Debian Linux. The candidate passed 410 source tests on both systems. In the ordinary four-game Mac practice run, the trial also answered **596/596** turns. It matched the installed results in all four games. [Four-game receipt](mac-four-games.json)

The longer clock reproduced all **360 original pictures and control requests** through **72.0 seconds** of game time. [Clock comparison](clock-prefix/)

The Linux repeat uses the same two seeds. [Linux clock conditions](https://github.com/lucronn/sdcp/issues/67#issuecomment-7898348520)

[Play the annotated replay](shield-recheck.mp4) · [Decision log and scores](results.json) · [Download the original pictures and turn logs](https://github.com/lucronn/sdcp/releases/download/flight-shield-recheck-evidence/decision-pictures.tar.gz) · [Rules recorded before testing](https://github.com/lucronn/sdcp/issues/67)

## What changed

After two ordinary sightings, the trial can accept one disputed shield if the fresh 7 × 7 white mask matches and all its bright RGB values remain within 16 of the last reading. A second rejected picture, changed shape, failed control receipt or missed observation ends the check. The flight controls and reach stay the same. [Player diff](candidate.patch) · [Frozen trial](candidate.ipynb) · [Installed notebook used for comparison](../flood-input-recovery/startup/candidate.ipynb) · [Notebook fingerprints and run order](freeze.json)

## Verify from the original pictures

From the repository root with Python 3.12, download the evidence and run the independent replay. It checks the SHA-256 of every original image, reads the pictured earnings and ship count, replays both frozen steering policies, checks the movement keys against the deployed player's requests and compares each pair's opening pictures and full inputs. The photograph collection includes the diagnostic and all four live holdouts. Identical images are stored once.

```sh
python -m pip install Pillow==13.0.0 numpy==2.5.5
gh release download flight-shield-recheck-evidence --pattern decision-pictures.tar.gz
python benchmarks/flight-shield-centers/evidence.py verify decision-pictures.tar.gz
```

[Archive checksum](pictures.sha256) · [Capture observer](capture.py) · [Paired run order](series.py) · [Mac source tests](mac-tests.txt) · [Linux source tests](linux-tests.txt)

[Four more Mac seeds](confirmation/) · [Watch all four pairs](confirmation/four-flights.mp4)

## Repeating the shield test on Linux

On the same two seeds, the trial earned **$3,350** on Debian Linux and the installed player earned **$3,530**. They finished with **6** and **5** ships respectively. The public gateway recorded 1,796 of 1,796 expected turns. The Linux comparison missed the release conditions. The installed player stays in place.

- Seed 1384971149 earned $1,630 with the trial and $1,770 with the installed player. The two finished with 3 and 3 ships respectively.
- Seed 697465198 earned $1,720 with the trial and $1,760 with the installed player. The two finished with 3 and 2 ships respectively.

The per-game wall-clock allowance was 540 s on the Linux runs. The game clock was fixed at 90 seconds per flight. [Clock rule recorded before reading earnings](https://github.com/lucronn/sdcp/issues/67#issuecomment-7898348520) · [Linux scorecard](linux-results.json) · [Linux picture archive](https://github.com/lucronn/sdcp/releases/download/flight-shield-recheck-evidence/linux-full-pictures.tar.gz) · [Archive checksum](linux-pictures.sha256)
