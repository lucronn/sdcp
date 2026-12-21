# Reading numbered tiles without the host fonts

A fresh Debian guest missed a printed five. Installing a font fixed the same notebook. This candidate carries the decimal glyphs it needs inside the notebook. Two independent Mac builds produced identical bytes and passed 492 tests each. The notebook grew by 21,810 bytes. On the Mac, both players read all 32 original board pictures correctly. [First Linux failures](../../card-pairs/linux-release/initial-suite.txt) · [Frozen identities](frozen.json) · [Original paired pictures and positions](original-boards.tar.gz)

On hosted x86 Linux, removing access to optional font files took the old notebook from 32 correct boards to zero. The candidate still read all 32, with zero incorrect readings. Eight images stayed reserved until after the candidate was frozen. [All 128 reads from both notebooks and both profiles](hosted-board-profile.json) · [Hosted check](https://github.com/lucronn/sdcp/actions/runs/50844550806)

![The original Linux puzzle, the earlier unread result and the candidate's complete grid](linux-board.png)

The live, independently seeded ARM64 games will determine whether to select this candidate. [Registered criteria](registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/92)

The archived screens come from the eight Mac and eight VPS runs of the Fifteen browser puzzle in the original SDCP scanline study. The independent game observer saved each initial and terminal position. The archive preserves their original JPEG bytes. [Original study](../../research-replays/measurements.json)
