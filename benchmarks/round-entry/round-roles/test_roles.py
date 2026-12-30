"""Replay the 12 × 12 opening matrix, retained safeguards and focused round-role cases."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PARENT = '647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f'
REGISTRATION = '00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1'
HISTORICAL = '7b40e635253bfef26a09890b977f3b417e685e0698a8fc99b879ff4b7f971896'
FOCUSED = '441405fb0d9617f4cc6e1b03dbee488ba2e26815e67a5b634fbe15382cea8707'
PREFIX = 'Space is the only button. '
START = 'Press Space to start or retry after game over.'
AGAIN = 'Ready to play? Press Space to start and press Space again after game over.'
SITUATIONS = ('start and replay questions', 'same key after loss', 'missing start tap',
              'missing replay tap', 'unbound first pronoun', 'unknown qualifier', 'replay hold',
              'conflicting key', 'unrelated instruction', 'negation', 'timing restriction',
              'pronoun after question', 'pronoun after event', 'incomplete second act')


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
    language = run_path(str(rounds / 'round-instructions/language.py'))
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
            heading = wording['registry']['controls'].split('\n', 1)[0]
            trial = decision(heading + '\n' + label)
            matches = trial == usual if usual['plan'] else not (trial['plan'] or trial['mode'])
            cells.append(dict(legend=name, wording=other, expected=usual, actual=trial, match=matches))

    # Retain the objective, legend and binding checks from revision 35.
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
        extra.append(dict(name=name, heading=heading, state=state))
    positives = []
    for declaration, wording, label, goal in (
        ('Only key: X. ', 'Tap X to begin your run. After a loss, press it again.', '[Hold] Walk', default_goal),
        ('Use only Enter. ', 'Begin by pressing Enter and press it again after a loss.', '[Tap] Turn', default_goal),
        (PREFIX, "Press Space to begin. Game over? Press that key again to jump back in!", '[Tap] Shoot', default_goal),
        (PREFIX, AGAIN, '[Tap] Jump\n[Hold] Fly', 'Only the best score counts.'),
        (PREFIX, AGAIN, '[Hold] Shoot [Release] Run', default_goal),
    ):
        key = {'Only key: X. ': 'X', 'Use only Enter. ': 'Enter', PREFIX: 'Space'}[declaration]
        base = decision(declaration + START.replace('Space', key) + '\n' + label, goal)
        state = decision(declaration + wording + '\n' + label, goal)
        positives.append(dict(heading=wording, legend=label, canonical=base, revised=state))

    lines = read(Path(__file__).with_name('focused.json'), FOCUSED)
    legends = language['LEGENDS']
    expected = [decision(PREFIX + START + '\n' + legend) for legend in legends]
    focused = []
    for index, (name, line) in enumerate(zip(SITUATIONS, lines, strict=True)):
        for legend, canonical in zip(legends, expected, strict=True):
            state = decision(PREFIX + line + '\n' + legend)
            focused.append(dict(name=name, heading=line, legend=legend, eligible=index < 2,
                                canonical=canonical, state=state))
    for legend in legends:
        suffix = legend + '. Press Space to open the map.'
        state = decision(PREFIX + lines[0] + '\n' + suffix)
        focused.append(dict(name='control suffix', heading=lines[0], legend=suffix, eligible=False, state=state))
    return dict(notebook=book_hash, agent=hashes['agent.py'], camera_request=wire, focused_deck=FOCUSED,
                registration=REGISTRATION, cases=len(cells), matching=sum(c['match'] for c in cells),
                matrix=cells, adverse=extra, role_checks=positives, focused=focused)


def verify(report, benchmarks):
    reference = read(benchmarks / 'round-entry/round-instructions/checks/instructions-candidate.json', HISTORICAL)
    parent = report['notebook'] == PARENT
    assert report['camera_request'] == reference['camera_request']
    assert report['cases'] == report['matching'] == 144
    for cell, old in zip(report['matrix'], reference['matrix'], strict=True):
        for key in ('legend', 'wording', 'expected'):
            assert cell[key] == old[key], cell
    if parent:
        for key in ('matrix', 'role_checks', 'agent'):
            assert report[key] == reference[key], key
        assert [dict(name=r['name'], state=r['state']) for r in report['adverse']] == reference['adverse']
    for case in report['role_checks']:
        assert case['canonical']['mode'] and case['revised'] == case['canonical'], case
    for case in report['adverse'] + report['focused']:
        state = case['state']
        if case.get('eligible'):
            assert case['canonical']['mode'] and (parent or state == case['canonical']), case
        else:
            assert state['mode'] is None and state['plan'] is None, case
    assert len(report['focused']) == 45


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('parent', 'candidate'))
    for field in ('build', 'kit', 'benchmarks', 'output'):
        cli.add_argument(field, type=lambda s: Path(s).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error('Use python -I -B with assertions enabled')
    args = cli.parse_args()
    with args.output.open('x') as output:
        print(json.dumps(experiment(args), indent=2, allow_nan=False), file=output)
    results = json.loads(args.output.read_bytes())
    verify(results, args.benchmarks)
    matching = sum(c['state'] == c['canonical'] for c in results['focused'] if c['eligible'])
    print(args.mode, '144/144 matrix, 23 retained checks,', matching, '/ 6 focused positives, 39 adverse rejections')
