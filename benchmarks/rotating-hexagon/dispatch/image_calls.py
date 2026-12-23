"""Count actual flight JPEG-reader calls separately from asking if the flight route applies."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

from benchmark import COURSES, HERE, observations, read, save


def audit(recordings, source, kit, role):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==read(HERE/'builds.json')[role]['agent']
    report = {}
    for course in COURSES:
        catalog, pairs = observations(recordings, course)
        actor = agent.Agent()
        counts = Counter()
        with ExitStack() as stack:
            for obj, method in ((actor,'prepare_flight_frame'),(actor,'choose'),(agent,'game_frame'),(agent,'game_thumbnail')):
                original = getattr(obj,method)
                def counted(*args, _method=method, _original=original, **kwargs):
                    counts[_method] += 1
                    return _original(*args,**kwargs)
                stack.enter_context(patch.object(obj,method,counted))
            for obs, expected in pairs:
                reply = actor.step(obs,catalog)
                assert (reply.tool,reply.params) == expected
        report[course] = dict(decisions=len(pairs), flight_route=counts['prepare_flight_frame'],
                              flight_classifier=counts['choose'], flight_image_reader=counts['game_frame'],
                              thumbnail_requests=counts['game_thumbnail'])
    return report


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('recordings','source','kit'):
        cli.add_argument(name,type=Path)
    cli.add_argument('role',choices=('release','trial'))
    cli.add_argument('--check',action='store_true')
    args = cli.parse_args()
    results = audit(args.recordings.resolve(),args.source.resolve(),args.kit.resolve(),args.role)
    path = HERE / ('image-calls-'+args.role+'.json')
    if args.check:
        assert results == read(path)
    else:
        save(path,results)
    print(results)
