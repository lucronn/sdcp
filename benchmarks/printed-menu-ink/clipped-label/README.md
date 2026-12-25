# Reading the part of a button the first crop missed

Two buttons in a recorded browser menu both said “Store Page”. The earlier player clicked one. Its first 193 × 29 crop cut through a letter on the other button, and the optical reader dropped that whole label as if the button were blank. The new player checks whether ink touches the edge in a pattern of letter strokes. When that happens, it reads a larger patch of the same button from the original picture. Here that meant 211 × 40 pixels. It recovered the second label and waited. The test verified every crop byte against the original JPEG on Mac and Ubuntu. [Watch the exact pixels](../../../media/practice-demos/clipped-menu-label/one-more-row.mp4) · [Crop trace](crop-trace.json) · [Patch](crop.patch) · [Boundary tests](test_clipped_print.py)

## What happened on unfamiliar menus

Both installed notebooks saw 120 identical browser pictures. I registered the criteria and froze the notebook before rendering the last 32 menus. The evaluator held the answer boxes. The player received the JPEG and requested label. It **passed** the registered Ubuntu panel test, with 5 newly correct decisions and 0 previously correct decisions lost across all 120. [Test plan](registration.md) · [Notebook freeze](candidate.json) · [New pictures](pictures.zip) · [Fixtures and answer key](panel.json)

| Ubuntu image set | Available targets found, earlier → revised | Duplicate or absent targets left alone, earlier → revised | Wrong clicks, earlier → revised |
| --- | ---: | ---: | ---: |
| First 32 | 14 → 14 / 16 | 16 → 16 / 16 | 0 → 0 |
| Earlier 24 | 11 → 11 / 12 | 12 → 12 / 12 | 0 → 0 |
| 32 from the first experiment | 16 → 16 / 16 | 15 → 16 / 16 | 1 → 0 |
| 32 rendered after freezing this repair | 13 → 16 / 16 | 15 → 16 / 16 | 1 → 0 |

Across all 120 Ubuntu menus, wrong clicks went from **2 to 0**. On the separately frozen 32, the Mac found 13 → 16 of 16 targets and correctly withheld 15 → 16 of 16 ambiguous or absent choices. The Mac reader was preloaded before measuring decisions. Three older targets on Ubuntu still went unread. [Ubuntu counts](ubuntu-panels.json) · [Every earlier decision](ubuntu-previous-panel.json) · [Every revised decision](ubuntu-trial-panel.json) · [Mac decisions and startup](mac-warm.json) · [Mac replay driver](../warm_panel.py)

## Game check

In fresh 30-second runs of the four-pad memory game, the earlier reader cleared **6** rounds on the uniquely named start button and the revised reader cleared **6**. On the duplicate opening they made **0 and 0** clicks. The original and repaired notebooks received the same opening picture and seed within each pair. [Organizer practice receipts](ubuntu-games.json) · [Original game cameras and notebook](https://github.com/lucronn/sdcp/releases/tag/complete-menu-labels)

The Mac and Ubuntu builds produced identical source and notebook bytes, compiled six native helpers and passed 911 installed tests. Run `python3 hosted.py /tmp/clipped-menu-run` here in the Ubuntu organizer environment to check the complete package, pictures and games in a fresh directory. [Ubuntu test output](installed-tests.txt) · [Checksums](package.json) · [Ubuntu build and game run](https://github.com/lucronn/sdcp/actions/runs/51728793967)

A fresh Ubuntu download reproduced every recorded picture and move in all four stock games, 149 decisions per game. Both offline save layouts passed. The installer verified 102 organizer files and rebuilt the notebook from the downloaded source. [Per-game scores and decisions](ubuntu-stock.json) · [Clean-download run](https://github.com/lucronn/sdcp/actions/runs/51729038267)
