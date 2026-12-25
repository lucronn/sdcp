"""Native English OCR worker for explicitly requested desktop pixels."""
import socket
import struct
import sys
import time

OCR_SCALE = 3
OCR_BORDER = 12


def receive_exact(channel, size, deadline=None):
    data = bytearray()
    while len(data) < size:
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('OCR deadline')
            channel.settimeout(remaining)
        part = channel.recv(size-len(data))
        if not part:
            raise EOFError('OCR worker closed')
        data.extend(part)
    return bytes(data)


def serve_ocr(fd):
    """Child process. Keep the English model loaded and release every page after recognition."""
    import ctypes
    import ctypes.util
    with socket.socket(fileno=fd) as channel:
        api = None
        try:
            lib = ctypes.CDLL(ctypes.util.find_library('tesseract') or 'libtesseract.so')
            ptr, num, string = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p
            signatures = (
                ('TessBaseAPICreate', ptr, ()), ('TessBaseAPIInit3', num, (ptr,string,string)),
                ('TessBaseAPISetPageSegMode', None, (ptr,num)),
                ('TessBaseAPISetImage', None, (ptr,string,num,num,num,num)),
                ('TessBaseAPIGetTsvText', ptr, (ptr,num)), ('TessDeleteText', None, (ptr,)),
                ('TessBaseAPIClear', None, (ptr,)), ('TessBaseAPIClearAdaptiveClassifier', None, (ptr,)),
                ('TessBaseAPIDelete', None, (ptr,)),
            )
            for name, result, args in signatures:
                fn = getattr(lib,name)
                fn.restype, fn.argtypes = result, args
            api = lib.TessBaseAPICreate()
            if not api or lib.TessBaseAPIInit3(api,None,b'eng'):
                channel.sendall(b'0')
                return
            lib.TessBaseAPISetPageSegMode(api,6)
            channel.sendall(b'1')
            limit = 256*OCR_SCALE+2*OCR_BORDER
            while True:
                width,height = struct.unpack('!HH',receive_exact(channel,4))
                if not (0 < width <= limit and 0 < height <= limit):
                    return
                pixels = receive_exact(channel,width*height)
                lib.TessBaseAPISetImage(api,pixels,width,height,1,width)
                value = lib.TessBaseAPIGetTsvText(api,0)
                if not value:
                    return
                try:
                    tsv = ctypes.string_at(value)
                finally:
                    lib.TessDeleteText(value)
                    lib.TessBaseAPIClear(api)
                    lib.TessBaseAPIClearAdaptiveClassifier(api)
                channel.sendall(struct.pack('!I',len(tsv))+tsv)
                del pixels, tsv
        except (OSError,AttributeError):
            if not api:
                try:
                    channel.sendall(b'0')
                except OSError:
                    pass
        except EOFError:
            pass
        finally:
            if api:
                lib.TessBaseAPIDelete(api)


if __name__ == '__main__':
    serve_ocr(int(sys.argv[1]))
