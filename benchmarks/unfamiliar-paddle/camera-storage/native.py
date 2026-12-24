"""Optional libjpeg-turbo 3 backend for bulk archive creation."""
import ctypes
from pathlib import Path
import shlex
import subprocess
from tempfile import TemporaryDirectory


def build():
    flags = shlex.split(subprocess.check_output(
        ['pkg-config','--cflags','--libs','libturbojpeg'], text=True))
    with TemporaryDirectory() as work:
        library = Path(work)/'camera.so'
        subprocess.run(['cc','-O2','-fPIC','-shared',str(Path(__file__).with_suffix('.c')),
                        '-o',str(library),*flags], check=True)
        lib = ctypes.CDLL(str(library))
    pointer = ctypes.c_void_p
    lib.camera_transform.argtypes = (ctypes.c_char_p,ctypes.c_size_t,ctypes.c_int,
                                     ctypes.POINTER(pointer),ctypes.POINTER(ctypes.c_size_t))
    lib.camera_transform.restype = ctypes.c_int
    lib.camera_free.argtypes = (pointer,)
    lib.camera_free.restype = None

    def recode(data, *options):
        dst = pointer()
        size = ctypes.c_size_t()
        try:
            status = lib.camera_transform(data,len(data),int(options == ('-optimize',)),
                                          ctypes.byref(dst),ctypes.byref(size))
            return ctypes.string_at(dst,size.value) if status == 0 else None
        finally:
            if dst:
                lib.camera_free(dst)
    return recode
