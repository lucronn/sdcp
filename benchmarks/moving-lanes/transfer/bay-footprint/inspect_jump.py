"""Read what the frozen participant measured from the camera before a changed jump."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def inspect(source, kit, game, frame):
    sys.path[:0] = [str(p.resolve()) for p in (source,kit,HERE.parent/'multiple-frogs')]
    from agent import Agent
    import moving_lanes
    from replay import replay
    result = {}
    active = False
    decide = Agent.step
    original = moving_lanes.wait_for_bay_width

    class Complete(Exception):
        pass

    def measured(board, lanes, turn, delay, uncertainty):
        answer = original(board,lanes,turn,delay,uncertainty)
        if active:
            hidden = moving_lanes.np.flatnonzero(~board.visible[board.row])
            speed = lanes[1].speed
            travel = speed * delay
            slack = abs(speed) * uncertainty
            segment = [float(hidden[0]+travel-slack),float(hidden[-1]+1+travel+slack)]
            goals = list(board.goals)
            relevant = [i for i,(a,b) in enumerate(goals) if a<=board.x+travel<b]
            result.update(wait=bool(answer),row=board.row,pitch=board.pitch,board_left=board.left,
                          player_center=board.x,guarded_silhouette=[int(hidden[0]),int(hidden[-1])+1],
                          current_bay=goals[relevant[0]] if len(relevant)==1 else None,
                          open_bays=goals, speed_px_s=speed, decision_s=turn, measured_contact_s=delay,
                          contact_uncertainty_s=uncertainty,projected_center=board.x+travel,
                          projected_edges=segment,after_one_wait=[x+speed*turn for x in segment])
        return answer

    def observed(player, obs, tools):
        nonlocal active
        active = obs.frame == frame
        answer = decide(player,obs,tools)
        if active:
            result.update(frame=frame,seconds=obs.elapsed_s,jpeg=sha256(obs.image).hexdigest(),
                          issued=[answer.tool,answer.params])
            raise Complete()
        return answer

    moving_lanes.wait_for_bay_width = measured
    Agent.step = observed
    try:
        replay(source,kit,game)
    except Complete:
        return result
    finally:
        Agent.step = decide
        moving_lanes.wait_for_bay_width = original
    raise ValueError('The requested camera observation was missing')


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('source','kit','game'):
        cli.add_argument(name,type=Path)
    cli.add_argument('frame',type=int)
    args=cli.parse_args()
    print(json.dumps(inspect(args.source,args.kit,args.game,args.frame),indent=2))
