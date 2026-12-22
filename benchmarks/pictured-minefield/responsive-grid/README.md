# Reading the whole board on a narrow screen

On the original Minesweeper game's 375-pixel layout, the released notebook read only the upper-left 25 squares. All 100 were visible. It opened 11 safe squares in a minute. The candidate locates all 100 centers on the same opening. Its largest error against the independently measured centers is half a pixel. [Released player's original bitmap and measurements](calibration/) · [Registered native game](https://github.com/lucronn/sdcp/issues/140)

![The two sets of detected centers on identical original game cameras](calibration/centers.png)

The board alternates between 35- and 36-pixel cell widths. The released reader extrapolated from the first two boundaries. After five cells, it expected the next edge in the wrong place. The candidate updates its spacing estimate as it sees more edges. It also checks contrast across three pixels when resizing spreads one edge over several pixels. On archived pictures scaled to 75% and 125%, it recovered both missing outside columns and stayed within half a pixel of the reference centers. [Archived image checks](archive-geometry.json) · [Change to the reader](reader.patch)

The external measurement follows the connected dark bevel of each covered square in the original JPEG. It requires ten rows of ten complete square bevels before reporting a reference grid. The player reads the image independently. The referee follows each click through the organizer acknowledgment and looks for the resulting tile change in the delivered pictures. [Picture checker](referee.py) · [Cell-center comparison](geometry.py)
