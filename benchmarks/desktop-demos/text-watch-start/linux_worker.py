"""Compare the installed native Tesseract command and the standalone worker on the same 24 crops."""
import csv
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import platform
import socket
import struct
import subprocess
import sys
from zipfile import ZipFile

from PIL import Image, ImageOps, ImageStat
from ocr_worker import OCR_BORDER, OCR_SCALE, receive_exact

HERE = Path(__file__).resolve().parent


def words(tsv):
    result = []
    for fields in csv.reader(tsv.decode().splitlines(), delimiter='\t', quoting=csv.QUOTE_NONE):
        if len(fields)==12 and fields[0]=='5' and fields[-1].strip():
            result.append(dict(word=fields[11],box=list(map(int,fields[6:10]))))
    return result


def check():
    worker=HERE/'ocr_worker.py'
    expected=json.loads((HERE/'sources.json').read_bytes())['deploy/vps/ocr_worker.py']['revised']
    assert sha256(worker.read_bytes()).hexdigest()==expected
    previous=HERE.parent/'first-changed-text'
    cases=json.loads((previous/'holdout.json').read_bytes())['results']
    assert len(cases)==24
    rows=[]
    with ZipFile(previous/'watch-patches.zip') as images:
        parent,child=socket.socketpair()
        with parent,child,subprocess.Popen([sys.executable,'-S',str(worker),str(child.fileno())],
                                           pass_fds=(child.fileno(),)) as job:
            child.close()
            parent.settimeout(5)
            assert receive_exact(parent,1)==b'1'
            for row in cases:
                reading=row['methods']['text']
                with Image.open(BytesIO(images.read(reading['image']))) as shot:
                    rgba=shot.convert('RGBA')
                assert sha256(rgba.tobytes()).hexdigest()==reading['pixels']
                if reading['stroke']:
                    x=reading['stroke'][1]-reading['bounds'][0]
                    rgba=rgba.crop((0,0,x,rgba.height))
                rgb=Image.new('RGB',rgba.size,'white')
                rgb.paste(rgba,mask=rgba.getchannel('A'))
                gray=rgb.convert('L')
                if ImageStat.Stat(gray).median[0]<128:
                    gray=ImageOps.invert(gray)
                gray=ImageOps.expand(gray.resize((gray.width*OCR_SCALE,gray.height*OCR_SCALE),
                                                 Image.Resampling.LANCZOS),border=OCR_BORDER,fill='white')
                parent.sendall(struct.pack('!HH',*gray.size)+gray.tobytes())
                length,=struct.unpack('!I',receive_exact(parent,4))
                assert length<=1_048_576
                actual=words(receive_exact(parent,length))
                image=BytesIO()
                gray.save(image,format='PPM')
                compared=subprocess.run(['tesseract','stdin','stdout','-l','eng','--psm','6','tsv'],
                                        input=image.getvalue(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True)
                baseline=words(compared.stdout)
                rows.append(dict(trial=row['trial'],edit=row['group'],worker=actual,command=baseline))
            parent.close()
            assert job.wait(timeout=5)==0
    matched=sum(r['worker']==r['command'] for r in rows)
    return dict(system=platform.platform(),python=platform.python_version(),
                tesseract=subprocess.check_output(['tesseract','--version'],text=True).splitlines()[0],
                matched=matched,rows=rows,worker_sha256=expected)


if __name__=='__main__':
    report=check()
    Path(sys.argv[1]).write_text(json.dumps(report,indent=2)+'\n')
    print(report['matched'],'of',len(report['rows']),'word and box comparisons matched')
    raise SystemExit(0 if report['matched']==len(report['rows']) else 1)
