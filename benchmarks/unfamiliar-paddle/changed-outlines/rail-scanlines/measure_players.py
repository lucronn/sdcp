"""Compare three frozen players and check every sampled rail band against the scalar reader."""
from argparse import ArgumentParser
from hashlib import sha256
import gzip
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import CASES, packets, play, source_path, timings

LANES = ('selected', 'previous', 'trial')


def audit(archives):
    import paddle

    native = paddle.scanline_edges
    evidence = {}
    for case in CASES:
        bands = []

        def checked(pixels, width, rows, threshold):
            edges = native(pixels, width, rows, threshold)
            assert rows == 5 and threshold == 45
            assert edges == paddle.portable_rail_edges(pixels, width)
            bands.append(dict(width=width, sha256=sha256(pixels).hexdigest(), edges=edges))
            return edges

        with patch.object(paddle, 'scanline_edges', checked):
            actions, _ = play(*packets(archives / (case + '.tar.xz')))
        assert bool(bands) == (case != 'trial-mouse')
        evidence[case] = dict(actions=actions, bands=bands)
    return evidence


def compare(sources, kit, archives, output):
    def run(mode, path):
        cmd = [sys.executable, str(Path(__file__).resolve()), mode, str(path), str(kit), str(archives)]
        return json.loads(subprocess.check_output(cmd))

    evidence = run('audit', sources['trial'])
    samples = {case: {lane: [] for lane in LANES} for case in CASES}
    order = []
    for index in range(7):
        start = index % len(LANES)
        lanes = LANES[start:] + LANES[:start]
        order.append(lanes)
        for lane in lanes:
            results = run('clock', sources[lane])
            for case, result in results.items():
                assert result['controls'] == evidence[case]['actions'], (case, lane)
                samples[case][lane].append(sum(result['ns']) / 1e6)

    summary = {}
    for case, measurements in samples.items():
        times = {lane: median(values) for lane, values in measurements.items()}
        bands = evidence[case]['bands']
        summary[case] = dict(actions=len(evidence[case]['actions']), bands=len(bands),
                             centers=sum(len(b['edges']) for b in bands), samples_ms=measurements,
                             medians_ms=times, savings={lane: 1 - times['trial']/times[lane]
                                                        for lane in ('selected', 'previous')})
    output.mkdir()
    (output / 'timing.json').write_text(json.dumps(dict(order=order, cases=summary), indent=2) + '\n')
    blob = json.dumps(evidence, separators=(',', ':')).encode()
    (output / 'bands.json.gz').write_bytes(gzip.compress(blob, mtime=0))
    return summary


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    for mode in ('audit', 'clock', 'compare'):
        group = sub.add_parser(mode)
        names = (*LANES, 'kit', 'archives', 'output') if mode == 'compare' else ('source', 'kit', 'archives')
        for name in names:
            group.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.mode == 'compare':
        print(json.dumps(compare({lane: getattr(args, lane) for lane in LANES},
                                 args.kit, args.archives, args.output), indent=2))
    else:
        source_path(args.source, args.kit)
        print(json.dumps((audit if args.mode == 'audit' else timings)(args.archives)))
