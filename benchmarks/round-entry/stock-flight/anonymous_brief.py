"""Replay the known stock flight with and without its optional public identity fields."""
from argparse import ArgumentParser
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_patrol import Tape, digest, installed, nonmovement, steering


DECISIONS = 729
IDENTITY = ('game_id', 'title', 'genre')


def run(build, kit, parent_game, candidate_game):
    sys.path.insert(0, str(kit.resolve()))
    parent, candidate = (Tape(kit, folder) for folder in (parent_game, candidate_game))
    practice = [json.loads((folder / 'practice.json').read_bytes()) for folder in (parent_game, candidate_game)]
    assert all(p['decision_grid']['observed_points'] == 2999 and p['decision_grid']['gaps'] == 0 for p in practice)
    assert practice[0]['seed'] == practice[1]['seed']
    notebook = digest((build / 'sdcp-contest.ipynb').read_bytes())
    agent_hash = digest((build / 'modules' / 'agent.py').read_bytes())
    assert notebook == practice[1]['notebook_sha256'] and agent_hash == practice[1]['source_sha256']
    info = {key: value for key, value in candidate.info.items() if key not in IDENTITY}
    assert set(candidate.info) - set(info) == set(IDENTITY)
    assert info['description'] and info['controls']
    pictures = sha256()
    replies = sha256()
    changes = []
    with installed(build) as module:
        from action_receipt import applied
        normal, anonymous = module.Agent(), module.Agent()
        for frame in range(4, 4*DECISIONS+1, 4):
            row, base = candidate.rows[frame], parent.rows[frame]
            observation = candidate.observation(frame)
            assert row['image_sha256'] == base['image_sha256']
            assert parent.observation(frame).image == observation.image
            pictures.update(bytes.fromhex(row['image_sha256']))
            original = normal.step(observation, candidate.tools)
            stripped = anonymous.step(replace(observation, info=info), candidate.tools)
            assert original == stripped, frame
            replies.update(json.dumps([original.tool, original.params, original.meta],
                                      sort_keys=True, separators=(',', ':')).encode() + b'\n')
            keys = steering(stripped.tool, stripped.params)
            assert (stripped.tool, keys) == (row['tool'], steering(row['tool'], row['params'])), frame
            if (base['tool'], base['params']) != (row['tool'], row['params']):
                old = candidate.protocol.Action(base['tool'], base['params'])
                new = candidate.protocol.Action(row['tool'], row['params'])
                assert nonmovement(old) == nonmovement(new)
                before = steering(old.tool, old.params)
                assert before != keys
                receipt = candidate.rows[frame+4]['previous']
                assert not receipt.get('refused') and applied(receipt, new.tool, frame, frame+4)
                changes.append(dict(frame=frame, seconds=row['seconds'], picture_sha256=row['image_sha256'],
                                    parent_keys=before, applied_candidate_keys=keys, candidate_receipt=receipt))
    assert [change['frame'] for change in changes] == [4 * DECISIONS]
    return dict(
        passed=True, recording='Known public Asteroid Capitalist stock course', seed=practice[1]['seed'],
        parent_notebook_sha256=practice[0]['notebook_sha256'], candidate_notebook_sha256=notebook,
        candidate_agent_sha256=agent_hash, kit_public_registry_sha256=digest((kit/'games.json').read_bytes()),
        parent_ledger_sha256=parent.ledger_hash, candidate_ledger_sha256=candidate.ledger_hash,
        removed_info_fields=list(IDENTITY), retained_info=info, decisions=DECISIONS,
        first_frame=4, last_frame=4*DECISIONS, matching_capture_pictures=DECISIONS,
        equal_full_returned_actions=DECISIONS, recorded_steering_matches_for_each_brief=DECISIONS,
        matched_earlier_complete_live_actions=DECISIONS-1, first_live_change=changes[0],
        pictures_sha256=pictures.hexdigest(), pictures_hash_format='Concatenated binary decision-JPEG SHA-256 digests in frame order.',
        replayed_actions_sha256=replies.hexdigest(), actions_hash_format='Sorted compact JSON [tool,params,meta] per line.',
        replay_input='One retained decision JPEG per grid point. Intermediate camera frames for lead aiming were unavailable.'
    )


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    for name in ('candidate_build', 'kit', 'parent_game', 'candidate_game', 'output'):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    result = run(args.candidate_build, args.kit, args.parent_game, args.candidate_game)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print(f"Verified {result['equal_full_returned_actions']} matching anonymous and usual replies.")
