"""Run a public game with the organizer, retaining pictures after its clock stops."""
import argparse
from contextlib import chdir, nullcontext
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def make_playback(book, trace, participant, destination):
    cells = read(book)
    agent, = [cell for cell in cells["cells"] if cell["id"] == "agent"]
    agent["source"] = ("%%writefile agent.py\n"+(HERE/"participant.py").read_text()).splitlines(keepends=True)
    tape = [{k:row[k] for k in ("frame","image","tool","params")} for row in read(trace)]
    (participant/"maze-tape.json").write_text(json.dumps(tape, separators=(",",":")))
    destination.write_text(json.dumps(cells)+"\n")


def play(source, kit, released, folder, camera, salt, minutes, tape, *, headed=False,
         game="blarglike", day=date(2026, 7, 23), profile_rendering=False):
    sys.path[:0] = [str(source),str(kit)]
    os.environ.update(GGA_ROOT=str(kit), GGA_GAMES=game, GGA_MINUTES=str(minutes))
    if headed:
        os.environ.pop("GGA_HEADLESS", None)
    else:
        os.environ["GGA_HEADLESS"] = "1"
    os.environ.pop("KAGGLE_IS_COMPETITION_RERUN",None)
    from kaggle_evaluation import gga_gateway
    from kaggle_evaluation.core import relay
    from practice_clock_file import mapped_events
    from practice_notebook import practice_clock, practice_seed, wait_for_server
    from practice_timing import local_session

    recorded = []

    class MeasuredGateway(gga_gateway.GGAGateway):
        pending = None

        def _observation_request(self, packet, tools):
            self.pending = packet, perf_counter_ns()
            return super()._observation_request(packet,tools)

        def predict(self,*args,**kwargs):
            reply=super().predict(*args,**kwargs)
            if self.pending is not None:
                packet, start=self.pending
                recorded.append((packet,reply,start,perf_counter_ns()))
                self.pending=None
            return reply

    folder.mkdir(parents=True)
    camera.mkdir(parents=True,exist_ok=True)
    work = folder/"notebook"
    work.mkdir()
    book=released
    if tape:
        book=folder/"diagnostic.ipynb"
        make_playback(released,tape,work,book)
    env=dict(os.environ, KAGGLE_IS_COMPETITION_RERUN="1", PYTHONPATH=str(kit), PYTHONUNBUFFERED="1")
    server=[sys.executable,source/"practice_notebook.py","--serve-mapped-reply-clocks",book]
    with (folder/"participant.log").open("w") as log:
        proc=subprocess.Popen(server,cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            port, identity=wait_for_server(proc,work)
            assert identity==sha256(book.read_bytes()).hexdigest()
            clock=local_session(read(work/"listening.json")["profile_clock"])
            with chdir(folder), practice_clock(day), practice_seed(salt):
                gateway=MeasuredGateway(file_share_dir=str(folder/"shared"))
                gateway.clients[gateway.server_names[0]]=relay.Client("127.0.0.1",ports=[port])
                gateway.set_response_timeout_seconds(gga_gateway.DECISION_LIMIT_S)
                timing = nullcontext()
                if profile_rendering:
                    from practice_render_clock import profile_games
                    timing = profile_games(gateway, folder)
                with timing:
                    gateway.run()
            with mapped_events(work,clock) as timer:
                while timer.readline():
                    pass
            shutil.copyfile(work/"agent-timings.jsonl",folder/"callback.jsonl")
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    rows=[]
    for packet,reply,start,end in recorded:
        images=[]
        for seconds,jpeg in packet["frames"]:
            key=sha256(jpeg).hexdigest()
            target=camera/(key+".jpg")
            if not target.exists():
                target.write_bytes(jpeg)
            images.append([seconds,key])
        assert images[-1][1]==sha256(packet["image"]).hexdigest()
        rows.append(dict(frame=packet["frame"],seconds=packet["elapsed_s"],image=images[-1][1],recent=images,
                         held=packet["held"],previous=packet["last_action"],tool=reply["tool"],
                         params=reply["params"],meta=reply.get("meta"),request_ns=start,reply_ns=end))
    (folder/"turns.json").write_text(json.dumps(rows,separators=(",",":"))+"\n")
    info=dict(notebook=identity, release=sha256(released.read_bytes()).hexdigest(), date=day.isoformat() if day else None,
              salt=salt, minutes=minutes, role="playback" if tape else "live", clock_session=clock)
    if tape:
        info["tape_sha256"]=sha256((work/"maze-tape.json").read_bytes()).hexdigest()
    (folder/"run.json").write_text(json.dumps(info,indent=2)+"\n")
    report, = read(folder/"gga_run_details.json")["per_game_results"]
    print(folder.name,len(rows),report["render_stats"],flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("source","kit","notebook","folder","pictures"):
        cli.add_argument(name,type=lambda v:Path(v).resolve())
    cli.add_argument("salt", nargs="?", help="Use this practice seed salt instead of the organizer's default")
    cli.add_argument("--game", choices=("blarglike", "asteroid_capitalist"), default="blarglike")
    cli.add_argument("--organizer-date", action="store_true", help="Use the unmodified organizer game clock origin")
    cli.add_argument("--minutes",type=float,default=.5)
    cli.add_argument("--tape",type=lambda v:Path(v).resolve())
    cli.add_argument("--headed", action="store_true", help="Run the organizer's normal window on the current display")
    a=cli.parse_args()
    day = None if a.organizer_date else date(2026, 7, 23)
    play(a.source,a.kit,a.notebook,a.folder,a.pictures,a.salt,a.minutes,a.tape,headed=a.headed,game=a.game,day=day)
