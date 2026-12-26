"""Check the original HUD, the reduced board filter, and the exact current-image cell crop."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys

from replay import frames, ledger


def check(source, kit, camera):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    import jpeg_rows
    from PIL import Image
    full = jpeg_rows.MazeBoardFilter.create()
    half = jpeg_rows.MazeBoardFilter.create_half()
    tile_rows = cells = 0
    for row, jpeg in frames(camera / "decisions.zst", ledger(camera)):
        if row["frame"] not in (8, 64, 292, 872, 900, 1796, 1844, 3120, 3832, 3840):
            continue
        native = jpeg_rows.read_rgb_source(jpeg, 1600, 1000)
        small = jpeg_rows.read_frame(jpeg, 1600, 1000, 2)
        assert native is not None and small is not None
        hud = jpeg_rows._maze_header(jpeg)
        assert hud.size == (1600, 40) and hud.tobytes() == native.rows(0, 40).tobytes()
        board = full.read(native)
        expected = small.rows(0, 500).resize((720,480), Image.Resampling.BILINEAR,
                                             box=tuple(v/2 for v in full.box))
        assert half.read(small, pixels=True) == expected.tobytes()
        location = (row.get("maze_tiles") or "").find(">")
        for i in sorted({0, 1, 29, 30, 127, 298, 486, 570, 599, max(0,location)}):
            ty, tx = divmod(i, 30)
            bounds = tx*24, ty*24, (tx+1)*24, (ty+1)*24
            actual = jpeg_rows._maze_tile(jpeg, i)
            assert actual == board.crop(bounds).tobytes(), (row["frame"],i)
            assert actual == agent.NativeMazePatch(jpeg).crop(bounds).tobytes()
            cells += 1
        if jpeg_rows._maze_header(jpeg[:len(jpeg)//2]) is not None:
            raise ValueError("An incomplete camera was accepted")
        tile_rows += 1
    if tile_rows != 10:
        raise ValueError(f"Expected ten development-frame checks, saw {tile_rows}")
    return {"pictures":tile_rows,"complete_huds":tile_rows,"half_boards":tile_rows,"exact_original_tiles":cells}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","kit","camera"):
        cli.add_argument(name,type=Path)
    a = cli.parse_args()
    print(check(a.source.resolve(),a.kit.resolve(),a.camera.resolve()))
