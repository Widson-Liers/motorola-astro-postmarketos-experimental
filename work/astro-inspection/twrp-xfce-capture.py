import ctypes as c
import mmap
import os
import time

x = c.CDLL("libX11.so.6")
def bind(name, result, *args):
    f = getattr(x, name)
    f.restype = result
    f.argtypes = args
    return f

ptr = c.c_void_p
op = bind("XOpenDisplay", ptr, c.c_char_p)
root = bind("XDefaultRootWindow", c.c_ulong, ptr)
get = bind("XGetImage", ptr, ptr, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint, c.c_ulong, c.c_int)
destroy = bind("XDestroyImage", c.c_int, ptr)
class Image(c.Structure):
    _fields_ = [(n,c.c_int) for n in ("width","height","xoffset","format")] + [("data",ptr)] + [(n,c.c_int) for n in ("byte_order","unit","bit_order","pad","depth","stride","bpp")]
d = op(b":1")
if not d:
    raise RuntimeError("X11 indisponivel")
window = root(d)
class Cursor(c.Structure):
    _fields_ = [("x",c.c_short),("y",c.c_short),("width",c.c_ushort),("height",c.c_ushort),("hot_x",c.c_ushort),("hot_y",c.c_ushort),("serial",c.c_ulong),("pixels",c.POINTER(c.c_ulong))]
fixes = c.CDLL("libXfixes.so.3")
fixes.XFixesGetCursorImage.argtypes = [ptr]
fixes.XFixesGetCursorImage.restype = c.POINTER(Cursor)
free = bind("XFree", c.c_int, ptr)
def paint_cursor(target):
    handle = fixes.XFixesGetCursorImage(d)
    if not handle:
        return
    try:
        cur = handle.contents
        for row in range(cur.height):
            y = cur.y - cur.hot_y + row
            if not 0 <= y < 1600:
                continue
            for col in range(cur.width):
                x = cur.x - cur.hot_x + col
                pixel = cur.pixels[row * cur.width + col]
                if 0 <= x < 720 and pixel >> 24 >= 128:
                    c.c_uint32.from_address(target + 4 * (720*y+x)).value = pixel
    finally:
        free(handle)
size = 720 * 1600 * 4
with open("/run/portrait.rgb", "a+b") as f:
    f.truncate(size)
    with mmap.mmap(f.fileno(),size) as output:
        target = c.addressof(c.c_char.from_buffer(output))
        while True:
            handle = get(d,window,0,0,720,1600,0xffffffff,2)
            if not handle:
                raise RuntimeError("XGetImage falhou")
            try:
                img = Image.from_address(handle)
                if (img.stride,img.bpp) != (2880,32):
                    raise RuntimeError("Formato inesperado")
                c.memmove(target,img.data,size)
                paint_cursor(target)
            finally:
                destroy(handle)
            time.sleep(0.12)
