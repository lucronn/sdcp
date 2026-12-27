"""Untimed checks against a full decode of each current Cavebots photograph."""
from contextlib import ExitStack
from hashlib import sha256
import json
from unittest.mock import patch


def audit(module, sequence):
    """Observe one installed player's real reads, with reference work outside step()."""
    import jpeg_rows
    from benchmark import new_player

    if not __debug__:
        raise RuntimeError("Enable assertions for camera verification")
    player = new_player(module)
    evidence = sha256()
    digs = []
    turns = decodes = rows = boards = crops = 0
    camera = module.cave_image
    crop = module.CaveView.crop
    balances = module.CaveManager.read_balances
    survey = module.cave_tiles
    sample = jpeg_rows.SampledRGBRows.sample

    def read(jpeg, **options):
        assert jpeg == obs.image and options.get("bands"), obs.frame
        view = camera(jpeg, **options)
        # The original reader constructs one view per native call. A lazy
        # second pass constructs its own view and contributes its own rows.
        if options.get("packed"):
            assert isinstance(view, module.CaveSurveyView), obs.frame
            mode = "packed"
            spans = view.frame.plan.intervals
            count = view.frame.plan.row_count
        elif options.get("requested"):
            assert isinstance(view, module.CaveBandsView), obs.frame
            mode = "bands"
            spans = [(start, end) for start, end, offset in view.spans]
            count = view.packed.height
        else:
            assert options.get("resource_first") and type(view) is module.CaveResourceView, obs.frame
            mode = "resource"
            spans = [view.interval]
            count = view.band.height
        assert sum(end - start for start, end in spans) == count > 0
        reads.append((mode, [list(pair) for pair in spans], count))
        return view

    def read_crop(view, box):
        image = crop(view, box)
        patches.append((box, image.tobytes()))
        return image

    def read_hud(manager, view):
        value = balances(manager, view)
        counters.append((manager.hud_pixels, value))
        return value

    def read_points(frame, points):
        colors = sample(frame, points)
        assert colors is not None, obs.frame
        probes.append(colors)
        return colors

    def read_board(view):
        board = survey(view)
        surveys.append(board)
        return board

    with ExitStack() as stack:
        stack.enter_context(patch.object(module, "cave_image", read))
        stack.enter_context(patch.object(module.CaveView, "crop", read_crop))
        stack.enter_context(patch.object(module.CaveManager, "read_balances", read_hud))
        stack.enter_context(patch.object(jpeg_rows.SampledRGBRows, "sample", read_points))
        stack.enter_context(patch.object(module, "cave_tiles", read_board))
        for turns, (obs, expected) in enumerate(sequence, 1):
            assert obs.frame == 4 * turns and obs.elapsed_s == obs.frame / 20
            order = player.cave.order
            core = player.cave.core
            reads, patches, counters, probes, surveys = [], [], [], [], []
            action = player.step(obs, [])
            assert (action.tool, action.params) == expected, obs.frame
            evidence.update(json.dumps([obs.frame, action.tool, action.params], sort_keys=True).encode())
            if not reads:
                assert action.tool == "skip" and not (patches or counters or probes or surveys), obs.frame
                continue

            # A fresh manager and a full Pillow raster force the uncached HUD
            # and scalar board readers even when the player reused its last HUD.
            source = camera(obs.image, bands=True)
            full = source.full()
            assert source.source_size == (800, 450) and full.size == (960, 540)
            (strip, value), = counters
            top, bottom = module.CaveManager.hud_source_rows
            assert strip == source.source.crop((0, top, 800, bottom)).tobytes(), obs.frame
            assert value == balances(module.CaveManager(), full), obs.frame
            evidence.update(strip)
            evidence.update(json.dumps(value).encode())
            for box, pixels in patches:
                assert pixels == full.crop(box).tobytes(), (obs.frame, box)
                evidence.update(json.dumps(box).encode())
                evidence.update(pixels)
            assert len(surveys) == len(probes) <= 1, obs.frame
            if surveys:
                pixels = full.load()
                rgb = bytes(channel for x, y in module.CAVE_BLOCK_CENTERS
                            for dx, dy in module.CAVE_BLOCK_PROBES
                            for channel in pixels[x + dx, y + dy])
                assert probes[0] == rgb and surveys[0] == survey(full), obs.frame
                evidence.update(rgb)
                evidence.update(json.dumps(sorted(surveys[0].items())).encode())

            decoded = sum(count for mode, spans, count in reads)
            decodes += len(reads)
            rows += decoded
            boards += len(surveys)
            crops += len(patches)
            if order and order.action == "dig" and order.delivered:
                x, y = order.point
                digs.append(dict(frame=obs.frame, age=obs.frame - order.frame,
                                 distance=abs(x - core[0]) + abs(y - core[1]),
                                 first=reads[0][0], decodes=len(reads), rows=decoded,
                                 board=bool(surveys), bands=[spans for mode, spans, count in reads]))
    assert decodes and boards and crops and digs
    return dict(turns=turns, decodes=decodes, rows=rows, boards=boards, crops=crops,
                evidence=evidence.hexdigest(), digs=digs)
