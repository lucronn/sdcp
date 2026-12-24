"""Run one real notebook across the mixed roster and retain each episode's camera."""
from argparse import ArgumentParser
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import os
from runpy import run_path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from stage_roster import ANONYMOUS, BENCH


def play(source, kit, notebook, output, reference=None):
    os.environ.update(GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES="all", GGA_MINUTES=".5")
    sys.path[:0] = [str(source),str(kit)]
    import practice_notebook
    from kaggle_evaluation.gga_gateway import GGAGateway
    recorder_type = run_path(str(BENCH/"unfamiliar-paddle/play.py"))["PictureRecorder"]
    original_episode, original_request = GGAGateway._play_episode, GGAGateway._observation_request
    records = []

    def episode(gateway, game, game_id, published, *args, **kwargs):
        folder = gateway.current_observer.folder
        prior = reference / folder.relative_to(output) / "pictures" if reference is not None else None
        camera = recorder_type(folder, reference=prior)
        gateway.mixed_camera = camera
        gateway.mixed_episode = dict(game=game_id,published=published,checked=0)
        assert published == (game_id not in ANONYMOUS)
        try:
            return original_episode(gateway,game,game_id,published,*args,**kwargs)
        finally:
            camera.finish()
            records.append(gateway.mixed_episode)
            del gateway.mixed_camera, gateway.mixed_episode

    def observed(gateway, packet, tools):
        current = gateway.mixed_episode
        info = packet["info"]
        identifying = {"title","game_id","genre"} & info.keys()
        if current["published"]:
            assert len(identifying)==3 and info["game_id"]==current["game"]
        else:
            assert not identifying
        if not current["checked"]:
            current["first_frame"] = packet["frame"]
            current["first_action"] = packet["last_action"]
        current["last_frame"] = packet["frame"]
        current["checked"] += 1
        request = original_request(gateway, packet, tools)
        gateway.mixed_camera.observe(packet, tools, request)
        return request

    args = SimpleNamespace(games="all",minutes=.5,notebook=notebook,output=output,
                           practice_date=date(2028,6,18),practice_seed_salt="eight-game-handoff",
                           hash_frames=True,cave_digs=True,maze_motion=False,reuse_tool_catalog=True)
    with patch.object(GGAGateway,"_play_episode",episode), patch.object(GGAGateway,"_observation_request",observed):
        try:
            practice_notebook.practice(args,kit)
        finally:
            if output.is_dir():
                (output/"episode-camera.json").write_text(json.dumps(records,indent=2)+"\n")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","kit","notebook","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--reuse-camera",type=Path,help="Reuse identical files from a previous mixed circuit")
    args=cli.parse_args()
    play(*(p.resolve() for p in (args.source,args.kit,args.notebook,args.output)),
         reference=args.reuse_camera.resolve() if args.reuse_camera else None)
