"""Compare two frozen boards readers in fresh Linux processes against original JPEGs."""
import argparse
import ast
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def first_read(source, picture):
    sys.path.insert(0,str(source))
    from PIL import Image
    from agent import game_thumbnail, number_models, ordered_board, ordered_grids
    jpeg=picture.read_bytes()
    assert number_models.cache_info().currsize==0
    wall, cpu=perf_counter_ns(),process_time_ns()
    with Image.open(BytesIO(jpeg)) as original:
        width=min(original.width,1024)
    surface=game_thumbnail(jpeg,width)
    boards=[value for grid in ordered_grids(surface) if (value:=ordered_board(surface,grid)) is not None]
    assert boards and all(value==boards[0] for value in boards)
    return dict(cpu_ms=(process_time_ns()-cpu)/1e6,wall_ms=(perf_counter_ns()-wall)/1e6,board=boards[0])


def templates(source):
    sys.path.insert(0,str(source))
    from agent import number_models
    result={}
    for side in (0,3,4):
        rows=number_models(side)
        result[str(side)]=dict(count=len(rows),sha256=sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest())
    return result


def scope(books):
    contents=[{cell["id"]:"".join(cell["source"]) for cell in read(p)["cells"]} for p in books]
    assert contents[0].keys()==contents[1].keys()
    assert {k for k in contents[0] if contents[0][k]!=contents[1][k]}=={"agent"}
    affected={"label_shape","number_models","ink_number"}
    structure=[]
    for cells in contents:
        code=ast.parse(cells["agent"].split("\n",1)[1])
        for node in code.body:
            if isinstance(node,ast.FunctionDef) and node.name in affected:
                node.body=[ast.Pass()]
        structure.append(ast.dump(code,include_attributes=False))
    assert structure[0]==structure[1]
    return sorted(affected)


def compare(study,portable,*,ordinary_only=False):
    sys.path.insert(0,str(portable))
    from board_profile import NAMES
    from rebuild import build
    identity=read(study/"frozen.json")
    portable_id=read(portable/"frozen.json")
    assert digest(study/"practice-source.tar.gz")==identity["source"]
    assert digest(portable/"practice-source.tar.gz")==portable_id["source"]
    assert identity["parent"]==portable_id["candidate"]
    assert digest(portable/"original-boards.tar.gz")=="9488083532d004180e790e589b7760990f009f0133902555678ad1a574abd31a"
    if not ordinary_only:
        assert sys.platform=="linux"
    output=dict(system=platform.system(),arch=platform.machine(),python=platform.python_version(),notebooks=identity,profiles={})
    with TemporaryDirectory() as temp:
        root=Path(temp)
        books=[]
        for role,archive in [("parent",portable/"practice-source.tar.gz"),("candidate",study/"practice-source.tar.gz")]:
            book=root/(role+".ipynb")
            build(archive,root/role,book,identity[role])
            helpers=sorted(p.name for p in (root/role).glob("*.so"))
            if len(helpers)!=6 or "jpeg_rows_v1.so" not in helpers:
                raise RuntimeError(f"{role} did not build its six native helpers. Found {helpers}")
            books.append(book)
        output["only_changed_functions"]=scope(books)
        pictures=root/"pictures";pictures.mkdir()
        with tarfile.open(portable/"original-boards.tar.gz") as bundle:
            labels=json.load(bundle.extractfile("boards.json"))
            for row in labels:
                key=row["jpeg"];file=pictures/(key+".jpg")
                file.write_bytes(bundle.extractfile(file.name).read())
                assert digest(file)==key
        assert len(labels)==len(list(pictures.glob("*.jpg")))==32
        empty=root/"no-fonts";(empty/"fonts").mkdir(parents=True)
        for profile in (["ordinary"] if ordinary_only else ["minimal","ordinary"]):
            env=os.environ.copy()
            if profile=="minimal":
                env.update(XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
            def call(role,*args,script=None):
                command=[sys.executable,script or Path(__file__).resolve(),*map(str,args)]
                return json.loads(subprocess.check_output(command,cwd=root/role,env=env,text=True))
            archived={}
            for role in ["parent","candidate"]:
                forms=call(role,"--templates",root/role)
                readings=call(role,"--worker",root/role,pictures,script=portable/"board_profile.py")
                installed=readings["fonts"]
                assert set(installed)==set(NAMES)
                if profile=="minimal":
                    assert not any(installed.values())
                elif not ordinary_only:
                    assert installed["DejaVuSans.ttf"] and installed["DejaVuSans-Bold.ttf"]
                observed=[dict(jpeg=row["jpeg"],read=readings["readings"][row["jpeg"]],
                               expected=row["board"],reserved=row["reserved"]) for row in labels]
                archived[role]=dict(templates=forms,fonts={k:bool(v) for k,v in installed.items()},boards=observed,
                                    exact=sum(r["read"]==r["expected"] for r in observed))
            timed={}
            for seed in [108,40219]:
                opening,=[r for r in labels if r["host"]=="VPS" and r["position"]=="initial" and r["seed"]==seed]
                sample=[]
                for pair in range(9):
                    ordered=("parent","candidate") if pair%2==0 else ("candidate","parent")
                    times={}
                    for role in ordered:
                        result=call(role,"--first",root/role,pictures/(opening["jpeg"]+".jpg"))
                        assert result["board"]==opening["board"]
                        times[role]={k:result[k] for k in ("cpu_ms","wall_ms")}
                    sample.append(dict(pair=pair+1,order=ordered,**times))
                stats={role:{k:round(median(s[role][k] for s in sample),3) for k in ("cpu_ms","wall_ms")}
                       for role in ("parent","candidate")}
                reduction=1-stats["candidate"]["cpu_ms"]/stats["parent"]["cpu_ms"]
                wins=sum(s["candidate"]["cpu_ms"]<s["parent"]["cpu_ms"] for s in sample)
                timed[str(opening["side"])]=dict(seed=seed,jpeg=opening["jpeg"],samples=sample,medians=stats,
                        cpu_reduction_pct=round(100*reduction,2),paired_cpu_wins=wins,
                        met_timing=(reduction>=.15 and wins>=7) if profile=="minimal" else reduction>=-.05)
            output["profiles"][profile]=dict(readers=archived,first_boards=timed,
                same_templates=archived["parent"]["templates"]==archived["candidate"]["templates"],
                correct_boards=all(v["exact"]==32 for v in archived.values()))
    output["meets_measured_criteria"]=all(entry["same_templates"] and entry["correct_boards"] and
              all(row["met_timing"] for row in entry["first_boards"].values()) for entry in output["profiles"].values())
    return output


if __name__=="__main__":
    if sys.argv[1:2]==["--first"]:
        print(json.dumps(first_read(Path(sys.argv[2]),Path(sys.argv[3]))))
    elif sys.argv[1:2]==["--templates"]:
        print(json.dumps(templates(Path(sys.argv[2]))))
    else:
        cli=argparse.ArgumentParser(description=__doc__)
        for arg in ("study","portable","output"):
            cli.add_argument(arg,type=Path)
        cli.add_argument("--ordinary-only",action="store_true")
        args=cli.parse_args()
        measurement=compare(args.study.resolve(),args.portable.resolve(),ordinary_only=args.ordinary_only)
        args.output.write_text(json.dumps(measurement,indent=2)+"\n")
        for name,entry in measurement["profiles"].items():
            print(name,{key:(row["medians"],row["cpu_reduction_pct"],row["paired_cpu_wins"]) for key,row in entry["first_boards"].items()},flush=True)
        print("Meets measured criteria:",measurement["meets_measured_criteria"],flush=True)
