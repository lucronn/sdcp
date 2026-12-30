"""Replay documented lifecycle instructions on one genuine organizer opening."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PARENT = '126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293'
REGISTRATION = '00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1'
CASES = 'aa949c8f37eeba86b99710040b5d4fefe028b0bb772f053a39e410d9e6f2708a'
PREFIX = 'Space is the only button. '
START = 'Press Space to start or retry after game over.'
AGAIN = 'Ready to play? Press Space to start and press Space again after game over.'


def read(path, expected):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == expected, path.name
    return json.loads(data)


def experiment(args):
    rounds = args.benchmarks / 'round-entry'
    checkpoint = run_path(str(rounds / 'late-road-reply/test_late.py'))
    notebook, modules = args.build / 'sdcp-contest.ipynb', args.build / 'modules'
    hashes = checkpoint['check_install'](notebook, modules)
    book_hash = sha256(notebook.read_bytes()).hexdigest()
    parent = args.mode == 'parent'
    assert (book_hash == PARENT) == parent
    language = run_path(str(Path(__file__).with_name('language.py')))
    packet, specs, wire = language['opening'](args.benchmarks, args.kit)
    sys.path.insert(0, str(modules))
    import agent
    from gga import protocol
    assert Path(agent.__file__).resolve().parent == modules
    tools = [protocol.ToolSpec(**s) for s in specs]
    default_goal = packet['info']['description']
    def decision(controls, goal=default_goal):
        obs = protocol.Observation(**dict(packet, info=dict(packet['info'], controls=controls, description=goal)))
        bot = agent.Agent()
        plan = agent.single_key_plan(controls.lower(), goal.lower())
        action = bot.step(obs, tools)
        protocol.validate(action.tool, action.params, obs.info['width'], obs.info['height'])
        timing = getattr(bot.unfamiliar, "timing", None)
        mode = None if not timing else dict(key=timing.key, jump=bool(timing.lift), shoot=timing.shooting,
                                            paired=timing.paired, schedules=timing.plans)
        return dict(plan=plan, mode=mode, reply=(action.tool, action.params))

    games = read(rounds / 'restart-phrases/transfer/registration.json', REGISTRATION)['games']
    cells = []
    for name, game in games.items():
        assert game['usual_controls'].startswith(PREFIX + START + '\n')
        label = game['usual_controls'].split('\n', 1)[1]
        usual = decision(game['usual_controls'])
        for other, wording in games.items():
            heading = wording['registry']['controls'].split('\n',1)[0]
            trial = decision(heading + '\n' + label)
            matches = trial == usual if usual['plan'] else not (trial['plan'] or trial['mode'])
            cells.append(dict(legend=name, wording=other, expected=usual, actual=trial, match=matches))
    if not parent:
        assert all(c['match'] for c in cells), [c for c in cells if not c['match']]
        assert any(c['expected']['plan'] is None for c in cells)

    book = read(rounds / 'control-reader/cases.json', CASES)
    legends = ('[Tap] Jump\n[Hold] Fly', '[Hold] Walk', '[Tap] Turn')
    expected = [decision(PREFIX + START + '\n' + legend) for legend in legends]
    assert all(c['mode'] for c in expected)
    known = []
    for a, author in enumerate(book, 1):
        for kind, lines in author.items():
            for index, line in enumerate(lines, 1):
                states = [decision(PREFIX + line + '\n' + label) for label in legends]
                active = any(s['mode'] or s['plan'] for s in states)
                known.append(dict(author=a, number=index, kind=kind, text=line,
                                  all_match=states == expected, any_active=bool(active), decisions=states))
    accepted = sum(r['all_match'] for r in known if r['kind']=='eligible')
    false_accepts = sum(r['any_active'] for r in known if r['kind']=='adverse')
    assert len(known)==48 and (accepted, false_accepts) == ((2,1) if parent else (22,0))

    extra = []
    for name, heading, legend, goal in (
        ('timed objective', AGAIN, '[Tap] Shoot', 'Only play on a green light.'),
        ('timed suffix', START, '[Hold] Fly', 'Play only on a green light.'),
        ('extra goal command', AGAIN, '[Tap] Shoot', 'Get points. Open the map.'),
        ('other bound goal key', AGAIN, '[Tap] Shoot', 'Get points. Z toggles the sound.'),
        ('extra after legend', AGAIN, '[Tap] Shoot. Press Space to open the map.', default_goal),
        ('exit clause after legend', AGAIN, '[Tap] Shoot. Press Space to quit.', default_goal),
        ('independent setup after legend', START, '[Tap] Shoot. Press Space to choose a character.', default_goal),
        ('new named key after legend', START, '[Tap] Shoot, and press Space to choose a character.', default_goal),
        ('exit inside play legend', START, '[Tap] Shoot and exit.', default_goal),
        ('auxiliary hold action', START, 'Hold Space to quit. [Release] Release', default_goal),
        ('conflicting legend key', AGAIN, '[Tap] Shoot. Press Z to start.', default_goal),
        ('no replay role', 'Press Space to start.', '[Tap] Shoot', default_goal),
        ('retry only', 'Game over? Hit Space to play another round.', '[Hold] Walk', default_goal),
        ('question proposes another key', 'Press Z to quit? ' + START, '[Tap] Shoot', default_goal),
        ('unknown qualifier', 'Blue stripe? ' + AGAIN, '[Tap] Shoot', default_goal),
        ('intervening command', 'Press Space to begin. Adjust the sound. Tap it again after game over.', '[Tap] Shoot', default_goal),
        ('unbound pronoun', 'Tap it to begin. Press Space again after game over.', '[Tap] Shoot', default_goal),
        ('overlong heading', ('Ready to play? '*60) + AGAIN, '[Tap] Shoot', default_goal),
    ):
        state = decision(PREFIX + heading + '\n' + legend, goal)
        extra.append(dict(name=name, state=state))
    if not parent:
        assert all(x['state']['plan'] is None and x['state']['mode'] is None for x in extra), extra

    positives = []
    for declaration, wording, label, goal in (
        ('Only key: X. ', 'Tap X to begin your run. After a loss, press it again.', '[Hold] Walk', default_goal),
        ('Use only Enter. ', 'Begin by pressing Enter and press it again after a loss.', '[Tap] Turn', default_goal),
        (PREFIX, "Press Space to begin. Game over? Press that key again to jump back in!", '[Tap] Shoot', default_goal),
        (PREFIX, AGAIN, '[Tap] Jump\n[Hold] Fly', 'Only the best score counts.'),
        (PREFIX, AGAIN, '[Hold] Shoot [Release] Run', default_goal),
    ):
        key = {'Only key: X. ':'X', 'Use only Enter. ':'Enter', PREFIX:'Space'}[declaration]
        base = decision(declaration + START.replace('Space', key) + '\n' + label, goal)
        state = decision(declaration + wording + '\n' + label, goal)
        positives.append(dict(heading=wording, legend=label, canonical=base, revised=state))
        if not parent:
            assert base['mode'] and base == state, positives[-1]
    return dict(notebook=book_hash, agent=hashes['agent.py'], camera_request=wire, deck=CASES,
                registration=REGISTRATION, cases=len(cells), matching=sum(c['match'] for c in cells),
                eligible=accepted, false_accepts=false_accepts, matrix=cells, prior=known,
                adverse=extra, role_checks=positives)


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('parent','candidate'))
    for field in ('build','kit','benchmarks','output'):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error('Use python -I -B with assertions enabled')
    args = cli.parse_args()
    results = experiment(args)
    with args.output.open('x') as output:
        print(json.dumps(results, indent=2), file=output)
    print(args.mode, results['matching'], '/', results['cases'], 'canonical plan/entry cases;',
          results['eligible'], '/ 24 recognized;', results['false_accepts'], '/ 24 adverse')
