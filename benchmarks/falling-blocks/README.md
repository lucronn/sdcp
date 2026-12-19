# First three minutes with falling blocks

The installed contest notebook placed 11 pieces and cleared zero rows. With the twelfth piece entering, the pile occupied seven of ten columns. Its fullest row had six blocks and there were 32 empty squares below other blocks. The game was still running when the three minutes ended. [Three original pictures](first-game.png) · [Every confirmed placement](outcome.json)

![The first falling piece, the board after six placements and the final picture](first-game.png)

The gateway received all 899 scheduled replies. They contained 182 arrow-key sequences and 717 waits. The notebook requested 48 left moves, 45 right moves, 31 rotations and 58 faster falls. The game also moves pieces downward under gravity. The organizer supplied no numeric score. [Original pictures, moves, receipts and output row](baseline.tar.xz)

This was the first run on the registered December 22 seed. The notebook ending in fd7d1a received the objective, controls, game pictures and input receipts. The organizer ran Steven Lambert’s unmodified game under an anonymous ID. [Registered before play](https://github.com/lucronn/sdcp/issues/46) · [Game by Steven Lambert](https://gist.github.com/straker/3c98304f8a6a9174efd8292800891ea1) · [Source identity](source.json)

Run `python measure.py` with NumPy, Pillow and Polars. It verifies each archived picture by digest, the organizer's game record and the Parquet row. It counts a placement when four adjoining cells remain in the pile and a separate piece appears at the top. A second count bounds the number of placements using the occupied area. Both find 11 pieces in this run. Run `python figure.py` to recreate the comparison.
