"""Keep the independent rounds' original camera JPEGs and organizer receipts."""
from pathlib import Path
import subprocess
import sys


def archive(root,target):
    files=[]
    for course in ('development','transfer'):
        for role in ('release','trial'):
            name=course+'-'+role
            files.extend([name+'.json',name+'/pictures',name+'/pictures.json',name+'/practice.json',
                          name+'/turns.jsonl',name+'/submission.parquet',name+'/gga_run_details.json',
                          name+'/notebook/listening.json'])
    subprocess.run(['tar','--zstd','-cf',str(target.resolve()),'-C',str(root.resolve()),*files],check=True)


if __name__=='__main__':
    archive(Path(sys.argv[1]),Path(sys.argv[2]))
