"""Reconcile both games, every camera comparison and the eight timing passes."""
from pathlib import Path
from statistics import median
import sys

from replay import COURSES, HERE, ROLES, read, save
sys.path.insert(0, str(HERE.parent / 'contest'))
from measure import lines, matching, recording, timing


def summarize(evidence):
    ids = read(HERE / 'builds.json')
    course = read(HERE / 'course.json')
    labels = read(HERE / 'scores.json')
    package = read(evidence / 'package.json')
    assert package == read(HERE / 'package.json')
    assert package['notebook'] == ids['trial']['notebook'] and len(package['native_helpers']) == 6
    pixels = read(evidence / 'pixels.json')
    assert pixels == read(HERE / 'mac-pixels.json')
    assert [pixels[k]['accepted_and_matched'] for k in (*COURSES, 'all_unique')] == [149, 149, 4417]
    cpu = {}
    for host, runs in [('mac', read(HERE / 'mac-cpu.json')), ('ubuntu', read(evidence / 'cpu.json'))]:
        assert runs['notebooks'] == ids
        if host == 'ubuntu':
            assert (runs['os'], runs['machine']) == ('Linux', 'x86_64') and type(runs['pinned_logical_cpu']) is int
        cpu[host] = {}
        for name in COURSES:
            course_cpu = runs['courses'][name]
            pairs = course_cpu['passes']
            assert [list(pair) for pair in pairs] == [list(ROLES), list(ROLES[::-1])] * 4
            assert all(row['matching'] == 149 and 0 < row['first_ns'] < row['total_ns']
                       for pair in [course_cpu['warm'], *pairs] for row in pair.values())
            ms = {role: median(pair[role]['total_ns'] for pair in pairs) / 1e6 for role in ROLES}
            pct = 100 * (1 - ms['trial'] / ms['release'])
            assert (ms, round(pct, 2), pct >= 25) == (course_cpu['median_episode_ms'],
                                                      course_cpu['cpu_saving_pct'], course_cpu['passed'])
            cpu[host][name] = dict(ms=ms, saving_pct=round(pct, 2), passed=pct >= 25)
    players = {}
    for role in course['order']:
        folder = evidence / role
        player, inputs, pictures = recording(folder, course, ids[role], labels)
        player['timings'] = timing(folder, lines(folder / 'turns.jsonl'))
        players[role] = (player, inputs, pictures)
    old, new = (players[r] for r in ROLES)
    controls, frames = matching(old[1], new[1]), matching(old[2], new[2])
    assert old[0]['seed'] == new[0]['seed']
    assert set(labels) == {p[0]['final_picture'] for p in players.values()}
    gates = dict(pixels=pixels['all_unique']['accepted_and_matched'] == 4417,
                 ubuntu_cpu=all(row['passed'] for row in cpu['ubuntu'].values()),
                 clock=all(p[0]['clock'] and p[0]['clean'] for p in players.values()),
                 controls=controls['ticks'] == controls['matching'] == 299,
                 frames=frames['ticks'] == frames['matching'] == 1196,
                 pictured_score=old[0]['score']['value'] is not None and old[0]['score']['value'] == new[0]['score']['value'],
                 package=package['installed_tests'] >= 748 and len(package['native_helpers']) == 6)
    return dict(cpu=cpu, pixels=pixels, native_players={r: p[0] for r, p in players.items()},
                controls=controls, frames=frames, gates=gates, qualified=all(gates.values()))


if __name__ == '__main__':
    result = summarize(Path(sys.argv[1]))
    if '--check' in sys.argv:
        assert result == read(HERE / 'results.json')
    else:
        save(HERE / 'results.json', result)
    print(result['gates'])
