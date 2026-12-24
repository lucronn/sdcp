"""Audit all reached turns in the ten-minute Linux maze and keep the live deadline separate."""
import json
from pathlib import Path
import sys

from verify import DRIVER, EARLIER, lines, move, read


def report(root):
    source = root / 'maze-capture'
    game = read(source / 'practice.json')
    native, = read(source / 'gga_run_details.json')['per_game_results']
    original = lines(source / 'turns.jsonl')
    points = native['cadence_stats']
    assert game['game'] == native['game_id'] == 'blarglike' and game['notebook_sha256'] == DRIVER
    assert game['minutes'] == 10 and native['render_stats']['wall_s'] == 840
    assert len(original) == game['steps'] == native['steps']
    assert not original[0]['previous']
    for previous, following in zip(original, original[1:]):
        receipt = following['previous']
        assert receipt['ok'] and receipt['tool'] == previous['tool'] and receipt['frame'] == following['frame']
    acknowledged = len(original) - 1
    assert acknowledged <= points['replies'] <= len(original)
    timings = []
    for index in (1, 2):
        name = f'maze-replay-{index}'
        result = read(root / name / 'comparison.json')
        assert result['recorded_turns'] == result['matched_prefix'] == len(original)
        assert result['status'] == 'matched_observations' and result['driver_notebook'] == DRIVER
        assert result['comparison_notebook'] == EARLIER
        checks = lines(root / name / 'turns.jsonl')
        for turn, check in zip(original, checks, strict=True):
            assert check['frame'] == turn['frame'] and check['image_sha256'] == turn['image_sha256']
            assert check['request_sha256'] == turn['recorded_request']['sha256']
            assert check['driver'] == check['comparison'] == move(turn)
        timing = read(root / (name + '-clock.json'))
        assert timing['exit'] == 0
        timings.append(timing['seconds'])
    clock = native['render_stats']
    complete = (game['game_s'] >= 600 and native['picture_stats']['drawn'] == 12000
                and points['replies'] - points['refused'] - points['dropped'] >= .99 * 2999 and clock['wall_capped_s'] is None
                and not any((clock['input_timeouts'], game['agent_errors'], points['relaunches'], points['dropped'], points['refused'])))
    return dict(game='blarglike', counted_as_full_game=complete, expected_game_s=600, reached_game_s=game['game_s'],
                expected_drawn=12000, picture_stats=native['picture_stats'], final_reply_frame=original[-1]['frame'],
                accepted=points['replies']-points['refused']-points['dropped'], applied_replies=points['replies'],
                notebook_replies=len(original), acknowledgments_in_following_requests=acknowledged,
                final_replies_without_recorded_application=len(original)-points['replies'], expected_turns=2999,
                timed_out=clock['input_timeouts'], participant_errors=game['agent_errors'], restarts=points['relaunches'],
                reached_grid=game['decision_grid'], pictured_peak=game.get('displayed_peak'), organizer_saved_score=game['gateway_row']['score'],
                original_wall_allowance_s=clock['wall_s'], episode_wall_s=clock['episode_wall_s'], wall_cap=clock['wall_capped_s'],
                source_command=read(root/'maze-capture-clock.json'), replay_seconds=timings,
                recorded_turns_verified_per_replay=len(original), request_recording=game['request_recording'],
                kit=read(root/'staged/stage.json'), driver=DRIVER, comparison=EARLIER)


if __name__ == '__main__':
    print(json.dumps(report(Path(sys.argv[1])), indent=2))
