# Reading numbered tiles without the host fonts

A fresh Debian guest missed a printed five. Installing a font fixed the same notebook. This candidate carries the decimal glyphs it needs inside the notebook. Two independent Mac builds produced identical bytes and passed 492 tests each. The notebook grew by 21,810 bytes. On the Mac, both players read all 32 original board pictures correctly. [First Linux failures](../../card-pairs/linux-release/initial-suite.txt) · [Frozen identities](frozen.json) · [Original paired pictures and positions](original-boards.tar.gz)

On hosted x86 Linux, removing access to optional font files took the old notebook from 32 correct boards to zero. The candidate still read all 32, with zero incorrect readings. Eight images stayed reserved until after the candidate was frozen. [All 128 reads from both notebooks and both profiles](hosted-board-profile.json) · [Hosted check](https://github.com/lucronn/sdcp/actions/runs/50844550806)

![The original Linux puzzle, the earlier unread result and the candidate's complete grid](linux-board.png)

The registered test uses two independently seeded ARM64 games. [Registered criteria](registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/92)

The archived screens come from the eight Mac and eight VPS runs of the Fifteen browser puzzle in the original SDCP scanline study. The independent game observer saved each initial and terminal position. The archive preserves their original JPEG bytes. [Original study](../../research-replays/measurements.json)

## Two fresh puzzles

I took the optional fonts away and gave both notebooks the same two new shuffles. The previous notebook solved **0 of 2**. The notebook carrying its own digit shapes solved **0 of 2**.

| Puzzle and frozen notebook | Ordered at the end | Moves verified in the next picture | Pictures seen | Final game clock |
| --- | --- | ---: | ---: | ---: |
| 3×3, Previous | No | 0 | 350 | 70.4 s |
| 3×3, Portable digits | No | 0 | 350 | 70.4 s |
| 4×4, Previous | No | 0 | 350 | 70.4 s |
| 4×4, Portable digits | No | 0 | 350 | 70.4 s |

The comparisons show both original game views from the first picture at 0.6 seconds until the shorter run ends. At five decisions per game second, the movies show one picture per decision. A move counts when it appears in the next game picture. [4×4 film](same-4x4.mp4) · [3×3 film](same-3x3.mp4) · [All original screens, controls and suite logs](live-evidence.tar.gz)

The earlier minimal-font source suite ran 491 tests and recorded 2 failures or errors. The candidate ran 492 in the minimal profile (pass) and 492 with ordinary fonts (pass). The previously installed practice notebook remains selected. [Full decision and profile measurements](live-results.json) · [Independent picture check](verify_live.py) · [Run the measurement checks](check_evidence.py) · [Exact candidate notebook](candidate.ipynb) · [Source archive](practice-source.tar.gz)

## What the fresh opening pictures contained

I replayed each untouched first picture in fresh participant processes using both font profiles. The numbers below count correctly read cells, including the empty square. Each action comes from the normal first callback. The diagnostic never sends that action to the browser. [First-picture observations](fresh-profile-diagnostic.json) · [Independent replay procedure](diagnose_openings.py)

| Board | Candidate font profile | Correct cells | Unread | Incorrect | First requested action |
| --- | --- | ---: | ---: | ---: | --- |
| 3×3 | Minimal | 8/9 | 1 | 0 | skip |
| 3×3 | Ordinary | 9/9 | 0 | 0 | click |
| 4×4 | Minimal | 14/16 | 2 | 0 | skip |
| 4×4 | Ordinary | 16/16 | 0 | 0 | click |
