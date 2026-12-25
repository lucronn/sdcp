"""Replay the first different arrow on the same photographed board at each search depth."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from panel import HERE, KEYS


def analyze(root, src):
    expected = json.loads((HERE/"release.json").read_bytes())["source"]
    assert sha256((src.parent/"practice-source.tar.gz").read_bytes()).hexdigest()==expected
    with tarfile.open(src.parent/"practice-source.tar.gz") as archive:
        assert archive.extractfile("merge_board.c").read() == (src/"merge_board.c").read_bytes()
    with TemporaryDirectory() as scratch:
        tmp=Path(scratch)
        c=tmp/"depth.c"
        c.write_text("""#include "merge_board.c"
int trace(const void *table, uint64_t board, int *directions, unsigned *work) {
    struct search *s=calloc(1,sizeof(*s));
    if (!s) return -1;
    s->table=table;
    s->remaining=UINT32_MAX;
    unsigned open=0;
    for (unsigned i=0;i<64;i+=4) if (!((board>>i)&15)) ++open;
    unsigned base=open<=6 ? 4 : 3;
    directions[0]=root_direction(s,board,base);
    work[0]=UINT32_MAX-s->remaining;
    s->remaining=24000;
    unsigned max_depth=open<=2 ? 6 : (open==3 ? 5 : base);
    if (supported_mass(board)+4*(max_depth-1)>=65536) max_depth=5;
    for (unsigned d=base+1;d<=max_depth;++d) {
        unsigned before=s->remaining;
        directions[d-base]=root_direction(s,board,d);
        work[d-base]=before-s->remaining;
        if (s->exhausted) break;
    }
    free(s);
    return (int)base;
}
""")
        lib=tmp/"d.so"
        subprocess.run(["cc","-std=c11","-O3","-shared","-fPIC","-I",str(src),str(c),"-o",str(lib)],check=True)
        l=ctypes.CDLL(str(lib))
        l.sdcp_merge_table_bytes.restype=ctypes.c_size_t
        l.sdcp_merge_prepare.argtypes=(ctypes.c_void_p,ctypes.c_size_t)
        size=l.sdcp_merge_table_bytes()
        table=ctypes.create_string_buffer(size)
        assert l.sdcp_merge_prepare(table,size)
        l.trace.argtypes=(ctypes.c_void_p,ctypes.c_uint64,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_uint))
        records={}
        for course in ("a","b"):
            sides=[]
            for role in ("previous","trial"):
                rows=json.loads((root/f"crowded-{course}-{role}"/"timeline.json").read_bytes())
                sides.append([r for r in rows if r["key"]])
            prefix=0
            for left,right in zip(*sides):
                if left["key"]==right["key"]:
                    prefix+=1
                    continue
                record=dict(matching_arrows=prefix,previous=left,trial=right)
                if left["board"] and left["board"]==right["board"]:
                    ranks=[tile.bit_length()-1 if tile else 0 for tile in left["board"]]
                    board=sum(rank<<(4*i) for i,rank in enumerate(ranks))
                    dirs=(ctypes.c_int*3)(-2,-2,-2)
                    work=(ctypes.c_uint*3)()
                    base=l.trace(table,board,dirs,work)
                    depths=[dict(depth=base+i,arrow=KEYS[d] if d>=0 else None,positions=work[i],complete=d>=0)
                            for i,d in enumerate(dirs) if d!=-2]
                    choices=[r["arrow"] for r in depths if r["complete"]]
                    record["search"]=depths
                    record["reproduced"]=bool(choices and left["key"]==choices[0] and right["key"]==choices[-1])
                records[course]=record
                break
            else:
                records[course]={"matching_arrows":prefix}
        return records

if __name__=="__main__":
    print(json.dumps(analyze(Path(sys.argv[1]),Path(sys.argv[2])),indent=2))
