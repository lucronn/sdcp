"""Count original opening checks that returned before inspecting their thumbnail."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from measure import CAMERAS, measure


def report(source, kit):
    assert sha256((source / 'agent.py').read_bytes()).hexdigest() == '41d63586098afb28d8a291e4bfcef42b92dd583e77f38dc3ec6dea445c580277'
    sys.path[:0] = [str(source), str(kit)]
    from agent import UnfamiliarGame
    original = UnfamiliarGame.enter
    result = {}
    for layout in ('A', 'B', 'D'):
        counts = Counter()

        def counted(player, obs, image, now):
            assert image is not None
            counts['opening_pictures'] += 1
            if player.guarded_start and (player.started or player.start_attempts >= 2):
                counts['discarded_before_pixel_check'] += 1
            return original(player, obs, image, now)

        parent, filename = CAMERAS['breakout']
        with patch.object(UnfamiliarGame, 'enter', counted):
            observed = measure((parent.parent / (layout + '-trial'), filename), 'breakout')
        result[layout] = {**counts, 'delivered_turns': observed['delivered_turns'],
                          'historical_controls_matched': observed['historical_controls_matched'],
                          'camera_sha256': observed['camera_sha256']}
    return result


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('kit', type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.release.resolve(), args.kit.resolve()), indent=2))
