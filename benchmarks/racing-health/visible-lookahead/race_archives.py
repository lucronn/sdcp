"""Extract a verified racing capture, including duplicate camera hard links."""
from hashlib import file_digest
import subprocess
import tarfile


def unpack_archive(item, archive, folder):
    with archive.open('rb') as source:
        assert archive.stat().st_size==item['bytes'] and file_digest(source,'sha256').hexdigest()==item['sha256']
    folder.mkdir()
    with subprocess.Popen(['zstd','-dc',archive],stdout=subprocess.PIPE) as decoder:
        with tarfile.open(fileobj=decoder.stdout,mode='r|') as compressed:
            compressed.extractall(folder,filter='data')
        while decoder.stdout.read(65536):
            pass
        if decoder.wait():
            raise ValueError(f'Truncated archive: {archive.name}')
