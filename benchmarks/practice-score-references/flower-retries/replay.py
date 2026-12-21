"""Replay either frozen notebook against the installed player's complete September 14 turn ledger."""
import argparse
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import shutil
from tempfile import TemporaryDirectory

from score import HERE, read, unpack


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player', choices=('selected','candidate'))
    parser.add_argument('source', type=Path)
    parser.add_argument('notebook', type=Path)
    parser.add_argument('organizer_sdk', type=Path, help='The public practice kit containing games.json and gga/')
    args = parser.parse_args()
    source,book,kit = (p.resolve() for p in (args.source,args.notebook,args.organizer_sdk))
    digest = sha256(book.read_bytes()).hexdigest()
    ids = read(HERE/'identity.json')
    assert digest == ids[args.player] and sha256((source/'agent.py').read_bytes()).hexdigest() == ids[args.player+'_agent']
    study = HERE.parents[1]/'maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve'
    replay = run_path(str(study/'short-rescue/qualification/partial-readings/replay.py'))
    agent = replay['LOAD_PLAYER'](book,kit,source)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/'game'
        circuit = Path(tmp)/'circuit'
        unpack(HERE.parent/'september-maze.tar.xz',root)
        unpack(HERE.parent/'september-circuit.tar.xz',circuit)
        shutil.copytree(circuit/'games/blarglike/opening', root/'opening', dirs_exist_ok=True)
        unpack(HERE/'opening-tail.tar.xz',root)
        result = replay['replay_decisions'](agent,digest,root,kit,11996,measure_images=True)
    assert result == read(HERE/'source-replay.json')[args.player], result
    print(args.player, result['matching_turns'], 'archived controls matched')
