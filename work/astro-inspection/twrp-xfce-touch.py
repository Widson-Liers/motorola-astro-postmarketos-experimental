import ctypes as c
import os
import struct

x = c.CDLL("libX11.so.6")
xt = c.CDLL("libXtst.so.6")
x.XOpenDisplay.argtypes = [c.c_char_p]
x.XOpenDisplay.restype = c.c_void_p
x.XFlush.argtypes = [c.c_void_p]
xt.XTestFakeMotionEvent.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.c_ulong]
xt.XTestFakeButtonEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
display = x.XOpenDisplay(b":1")
if not display:
    raise RuntimeError("X11 indisponivel")

event = struct.Struct("@llHHi")
slot = 0
active = False
pressed = False
px = py = None
with open("/dev/input/event2", "rb", buffering=0) as touch:
    print("Leitor de toque ativo", flush=True)
    while True:
        _, _, kind, code, value = event.unpack(touch.read(event.size))
        if kind == 3 and code == 47:
            slot = value
        elif kind == 3 and slot == 0:
            if code == 57:
                active = value >= 0
            elif code == 53:
                px = max(0, min(719, value))
            elif code == 54:
                py = max(0, min(1599, value))
        elif kind == 0 and code == 3:
            if pressed:
                xt.XTestFakeButtonEvent(display, 1, 0, 0)
                x.XFlush(display)
            active = pressed = False
            px = py = None
        elif kind == 0 and code == 0:
            if active and px is not None and py is not None:
                xt.XTestFakeMotionEvent(display, 0, px, py, 0)
                if not pressed:
                    xt.XTestFakeButtonEvent(display, 1, 1, 0)
                    pressed = True
            elif not active and pressed:
                xt.XTestFakeButtonEvent(display, 1, 0, 0)
                pressed = False
            x.XFlush(display)
