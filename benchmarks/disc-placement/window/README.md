# Keeping the toolbar outside the Reversi board

On the full-window follow-up the original reader included a colored button below the board. Its estimated width was 410 pixels and its estimated height was 424 in the working image. It rejected the uneven cells and stayed at the opening.

This revision tries square bounds fitted to either end of the shorter dimension when the initial cell check fails. Every cell still has to agree on the playing surface. It rechecks each new picture against the previous grid while the grid continues to pass.

Use the same two sizes and practice seed from the first comparison on fuyu77/reversi. Count black clicks which lead to visible placements, report the terminal count if the round finishes, and retain any unresolved pictures. This is a follow-up on a known board. The first two games and their original promotion criteria stand.
