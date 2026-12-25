# Remembering the colors of a returning flash

When a pad goes dark and lights up again, the camera can send exactly the same JPEG it sent two pictures ago. The previous notebook took a new measurement each time. The revision keeps the four measured colors for up to eight recent pictures. It reuses them only when the bytes and the four measurement positions still match. It checks the clock, clicks, echoes and board movement on every frame. Oversized pictures bypass retention. Failed native reads fall back to the full thumbnail. The extra JPEG storage is bounded at 512 KiB per reader. [Actual source change](recurring.patch) · [Geometry, eviction and fallback tests](test_recurring_readings.py)

[Watch eight seconds from level 49 at original speed](https://lucronn.github.io/sdcp/#replay-fda97468322cc003). Both notebooks see the same board. The counters show how many times each called the native JPEG reader for the rows crossing the four pads. The latest measurement appears in four color swatches. A repeated picture still arrives at the player in full.

| Host and original camera | Previous row reads | Revised row reads | Previous whole-player CPU | Revised whole-player CPU |
| --- | ---: | ---: | ---: | ---: |
| Mac, ten minutes on Hard | 2,950 | 504 | 1,051 ms | 269 ms |
| Mac, thirty seconds on Easy with a repeated picture | 286 | 122 | 113 ms | 62 ms |
| Ubuntu, ten minutes on Hard | 2,950 | 504 | 2,198 ms | 592 ms |
| Ubuntu, thirty seconds on Easy with a repeated picture | 286 | 122 | 235 ms | 135 ms |

Both notebooks made all 2,999 moves from the Hard recording and all 149 from Easy. Each reported the same colors, sample positions, phases and camera ticks on all 11,995 Hard and 595 Easy readings. I timed seven fresh processes per notebook and camera, alternating order. The CPU numbers are medians of total time inside the player. Each observation received newly copied JPEG buffers. [Hard measurements](mac-hard.json) · [Easy measurements](mac-easy.json) · [Original Linux Hard and Mac Easy cameras](https://github.com/lucronn/sdcp/releases/tag/first-fading-control) · [Preregistered thresholds](registration.md)

On Hard, the additional cache held at most eight JPEG keys totaling 266,732 bytes. It supplied 2,446 of the 2,950 requests. On Easy it held at most 251,516 bytes and supplied 164 of 286 requests. These counts measure the retained JPEG payloads. [Hard retention trace](retained-hard.json) · [Easy retention trace](retained-easy.json) · [Measure the cache](retention.py)

## Fresh games and the contest download

Both versions cleared **ten rounds in one minute** on Mac and Ubuntu. On each host they received 1,196 pictures and answered 299 times. Each cleared round has a visible cue, accepted clicks, visible responses and the next level heading. On the fresh Mac game, median time from the gateway request to its reply fell from 2.96 to 1.83 ms. On Ubuntu the medians were 5.55 and 4.35 ms. These are separate live games. The replay table times the player's CPU on identical inputs. [Mac games](mac-fresh.json) · [Ubuntu games](ubuntu-fresh.json) · [Mac reply-time summary](mac-relay.json) · [Ubuntu reply-time summary](ubuntu-relay.json)

The selected download passed 873 installed tests. On both hosts it preserved all 596 moves and decision pictures across four stock games. A copy from the private Kaggle save matched all 6,418 recorded moves across 32 episodes in both orders on both hosts. The Ubuntu runner also exercised both notebook save layouts. [Release qualification](qualification.json) · [Kaggle save](hosted.json) · [Release files and checksums](archives.json)

The first Ubuntu timing worker stopped before taking samples because its setup passed a literal backslash and n into Python. The corrected worker used the same two frozen notebooks. The fresh-game and stock jobs ran under both workflows. [First run](https://github.com/lucronn/sdcp/actions/runs/51704377895) · [Corrected run](https://github.com/lucronn/sdcp/actions/runs/51704621795) · [Ubuntu Hard samples](ubuntu-hard.json) · [Ubuntu Easy samples](ubuntu-easy.json)

The same reader was also replayed on fresh keyboard-start boards by two other authors. The original player supplied the live cameras. On Rohinsai4529’s game, the two readers made 245 and 178 native reads. On Ankita15k’s game they made 107 and 50. Both versions reproduced all 149 original moves and every sampled color in each game. [Transfer measurements](transfer.json) · [Original board sources](../../flash-format/stage_boards.py).

## Check the ordinary download

GitHub's main commit selected this release while the raw main-branch README still linked to the preceding notebook. The practice installer now reads the README at the commit GitHub advertises, then verifies the selected asset and its bytes. I ran it in the existing contest workspace and an empty workspace. The empty workspace’s copy cleared six rounds in a fresh delayed Easy game. It matched 149 of 149 decisions and 596 of 596 pictures from the earlier release's game. [Observed release disagreement](registry-observation.json) · [Installed game and camera check](installed-entry.json) · [Installer](../../../submission-output/sync_notebook.py)

The repeated Ubuntu jobs also have separate receipts. [Second fresh pair](ubuntu-fresh-repeat.json) · [Second standard-game check](ubuntu-stock-repeat.json)

## Reproduce

Extract the preceding [first-fading-control](https://github.com/lucronn/sdcp/releases/tag/first-fading-control) source archive into `BEFORE` and prepare the original organizer kit. Build the previous notebook's native helper cell in `BEFORE`. Extract `hard-full-after.tar.gz` for the Hard camera and the `delayed-easy-after` directory from `mac-fresh.tar.gz` for the Easy camera. Then run the following from this directory.

```sh
python build.py practice-source.tar.gz KIT NEW
python ../replay.py --compare BEFORE NEW/installed KIT HARD_CAMERA --builds builds.json --output hard.json
python ../replay.py --compare BEFORE NEW/installed KIT EASY_CAMERA --builds builds.json --output easy.json
```

[Download the frozen revision](https://github.com/lucronn/sdcp/releases/tag/recurring-color-readings) · [Follow the native comparisons](https://github.com/lucronn/sdcp/issues/227)
