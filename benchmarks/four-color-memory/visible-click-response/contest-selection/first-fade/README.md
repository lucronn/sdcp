# The first flash after the board moves

A board moves up the screen as the start menu disappears. The previous player could follow the movement only while every pad still looked idle. If the first pad had already begun to fade, it lost the whole round. I changed the reader to look for three steady pad colors and a fourth painted pad that has moved with them. It can follow the movement while that fourth color still lies below the threshold for a flash. It waits for a visible flash and release before clicking. [Source change](translation.patch) · [Missing, ambiguous, already active and misaligned controls](test_translation_fade.py)

![The menu, the board mid-fade and the first flash on the original green-cue camera](first-flash.png)

At 0.55 seconds on the original camera, all four pads had moved up by 14 or 15 thumbnail pixels. Three still had their idle colors. Green differed from its idle reading by 14 levels. On the next picture the green flash crossed the reader’s threshold. I gave each notebook two recorded openings and then exchanged their single different picture. The old notebook answered green on two of four. The new one answered on all four. It clicked at x=621 in the later opening and x=610 in the earlier one. Both landed inside the same 200-pixel-wide green pad. My first diagnostic mistakenly required x=610. The scorer now checks the target directly against the original camera. [All eight notebook traces](opening-replays.json) · [Positions and RGB measurements](frame-readings.json)

In a fresh 30-second Easy game the first flash was **red**. I made both notebooks receive their previous picture again at 0.50 seconds. The earlier player clicked the menu and waited, completing **zero rounds**. The revision completed **six**. The old run’s camera had naturally repeated the menu picture. The revised run’s camera had shown the board, so the harness replaced that single picture with the preceding menu picture. Later live pictures could differ between runs. When I replayed each exact sequence of requests through both notebooks, only the revision answered red on either camera. [Watch the fresh games](../../../../../media/practice-demos/first-fading-control/catching-the-first-flash.mp4) · [Both notebooks on identical requests](mac-crossed.json) · [Camera-delay harness](delay_frame.py)

The first practice harness attached the delay to an optional label-removal step that these anonymous games bypass. It stopped without a delay receipt. Its result is excluded from the comparison. The corrected harness records the original JPEGs and verifies what the organizer delivered. The two notebook pins stayed the same. [First Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51701188440) · [Corrected native run](https://github.com/lucronn/sdcp/actions/runs/51701310891) · [Round-verification protocol](registration.md) · [Ten-minute comparison](full-clock.md) · [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/first-fading-control) · [Issue 226](https://github.com/lucronn/sdcp/issues/226)

## Native practice results

| Native host and game | Previous rounds | Revised rounds |
| --- | ---: | ---: |
| Mac Easy | 6 | 6 |
| Mac Hard | 8 | 8 |
| Mac Easy, one repeated picture | 0 | 6 |
| Ubuntu Easy | 6 | 6 |
| Ubuntu Hard | 8 | 8 |
| Ubuntu Easy, one repeated picture | 0 | 6 |

Each game ran for 30 seconds. The independent scorer requires a visible cue, accepted clicks on the corresponding pads, visible responses and the next level heading. On Ubuntu both delayed games originally had a new picture at 0.50 seconds. The recorder confirmed that both players received the preceding menu picture instead. [Mac scorecards](mac-fresh.json) · [Ubuntu scorecards](ubuntu-fresh.json) · [Both notebooks on the Ubuntu camera inputs, replayed on Mac](ubuntu-crossed.json)

Each native host matched all 596 controls and decision-time pictures in the four public games. The Kaggle-saved notebook matched all 6,418 recorded moves in each of two orders of 32 short episodes on both machines. All 870 installed tests, both Linux save layouts and a private Kaggle CPU save passed. [Standard Mac games](mac-stock.json) · [Standard Ubuntu games](ubuntu-stock.json) · [Mac episode replays](mac-boundaries.json) · [Ubuntu episode replays](ubuntu-boundaries.json) · [Kaggle receipt](hosted.json) · [Selection checks](qualification.json)

I installed the public download in the contest workspace and in an empty workspace. Each copy played a fresh delayed Easy game and cleared six rounds. Both matched all 149 earlier Mac decisions. The first matched 595 of 596 camera pictures and the clean install matched all 596. [Both public installs and game results](normal-entry.json)

## A full ten minutes on Hard

With the ordinary camera, both versions cleared **49 rounds** and were playing level 50 when time ran out. They played on separate Ubuntu workers with the same seed and starting picture. They made the same 2,999 decisions, including 1,252 clicks. Eleven of the 11,996 pictures differed between the two cameras. Each completed round has a visible cue, an accepted sequence of clicks, visible responses and a new level heading. The practice gateway returned no raw score and saved 0.0 for both. [Game results](full-clock.json) · [Previous player's rounds](full-before-rounds.json) · [Revised player's rounds](full-after-rounds.json) · [Headings from the original pictures](full-headings.png) · [Both Linux workers](https://github.com/lucronn/sdcp/actions/runs/51701474241)

![Both original cameras show level 50 at 599.80 seconds](full-clock.png)

## Reproduce

Build from the source archive in the preceding [contest-memory-paddle release](https://github.com/lucronn/sdcp/releases/tag/contest-memory-paddle), with the original organizer kit. With the dependencies used in CI, run the following from this directory. The prefix test takes the restored `mac-fresh.tar.gz` recordings from that preceding release. Each package directory needs its frozen notebook and its `source` or `installed` directory.

```sh
python build.py BEFORE/practice-source.tar.gz KIT AFTER
python replay_prefix.py ORIGINAL_MAC_GAMES NEW_PREFIX AFTER/installed KIT BEFORE/sdcp-contest.ipynb AFTER/sdcp-contest.ipynb
python fresh_trial.py NEW_GAMES KIT BEFORE AFTER
python paired_prefix.py NEW_GAMES NEW_CROSS KIT AFTER/installed BEFORE/sdcp-contest.ipynb AFTER/sdcp-contest.ipynb
python selection.py
```

[Public release assets and checksums](archives.json) · [Native practice workflow](https://github.com/lucronn/sdcp/actions/runs/51701310891) · [Native 32-episode verification](https://github.com/lucronn/sdcp/actions/runs/51701474288)

Extract the release's two `hard-full-*.tar.gz` files into `GAMES/before` and `GAMES/after`, then run `python full_audit.py GAMES CAPTIONS full-clock.json` to regenerate the ten-minute counts and final picture.
