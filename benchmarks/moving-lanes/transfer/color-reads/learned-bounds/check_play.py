"""Rescore the original September pictures and both four-game organizer circuits."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[3]


def live(old, new, source, books):
    sys.path[:0]=[str(HERE.parents[1]/"bay-footprint"),str(source)]
    from jpeg_rows import read_rows
    from score_panel import score_course
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        (root/"cameras").mkdir()
        (root/"cameras/release").symlink_to(old,target_is_directory=True)
        (root/"cameras/trial").symlink_to(new,target_is_directory=True)
        return score_course("september",root,read_rows,
                            courses={"september":("2031-09-05","rgb-limits-live-2031-09-05")},
                            notebooks=books)


def stock(old,new,books,raw):
    sys.path.insert(0,str(BENCH/"crate-pushing/goal-check"))
    from roster import read_circuit,compare_circuits
    return compare_circuits(read_circuit(old,books[0],raw=raw),read_circuit(new,books[1],raw=raw))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("stock","live"))
    cli.add_argument("previous",type=Path)
    cli.add_argument("candidate",type=Path)
    cli.add_argument("--source",type=Path,help="Installed candidate source for live camera decoding")
    cli.add_argument("--raw",action="store_true",help="Read the uncompressed original four-game directories")
    cli.add_argument("--road",action="store_true",help="Compare the combined vision and road trial")
    cli.add_argument("--ubuntu",action="store_true",help="Check the combined notebook against the hosted short stock report")
    cli.add_argument("--check",action="store_true")
    args=cli.parse_args()
    if args.ubuntu and (not args.road or args.mode!="stock"):
        cli.error("--ubuntu applies to the combined notebook stock comparison")
    folder=HERE/"road-margins" if args.road else HERE
    pins=json.loads((HERE/"notebooks.json").read_bytes())
    book=json.loads((folder/"notebook.json").read_bytes())["candidate"] if args.road else pins["candidate"]
    books=(pins["previous"],book)
    old,new=args.previous.resolve(),args.candidate.resolve()
    if args.mode=="live":
        if not args.source: cli.error("--source is required for the live camera comparison")
        res=live(old,new,args.source.resolve(),books)
    else:
        res=stock(old,new,books,args.raw)
    if args.check:
        expected=(json.loads((folder/"ubuntu-stock.json").read_bytes())["stock"] if args.ubuntu else
                  json.loads((folder/(args.mode+".json")).read_bytes()))
        assert json.loads(json.dumps(res))==expected
        print("Both sets of original receipts matched the published comparison.")
    else:
        print(json.dumps(res,indent=2))
