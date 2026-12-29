"""Область окна для мыши в X11. Картинку она не обрезает, поэтому края не рвутся, даже если форма чуть запоздала."""
import ctypes as C


class R(C.Structure):
    _fields_ = [('x', C.c_short), ('y', C.c_short), ('w', C.c_ushort), ('h', C.c_ushort)]


class Shape:
    def __init__(self):
        self.ok = False
        try:
            self.x = C.CDLL('libX11.so.6')
            self.e = C.CDLL('libXext.so.6')
            self.x.XOpenDisplay.restype = C.c_void_p
            self.d = self.x.XOpenDisplay(None)
            self.e.XShapeCombineRectangles.argtypes = [
                C.c_void_p, C.c_ulong, C.c_int, C.c_int, C.c_int, C.POINTER(R), C.c_int, C.c_int, C.c_int
            ]
            self.x.XFlush.argtypes = [C.c_void_p]
            self.x.XSync.argtypes = [C.c_void_p, C.c_int]
            self.ok = bool(self.d)
            # окно могло только что исчезнуть, это не повод падать
            self._h = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)(lambda a, b: 0)
            self.x.XSetErrorHandler(self._h)
        except OSError:
            pass

    def set(self, win, rects):
        a = (R * max(1, len(rects)))(*[R(*map(int, q)) for q in rects])
        self.e.XShapeCombineRectangles(self.d, int(win), 2, 0, 0, a, len(rects), 0, 0)
        self.x.XFlush(self.d)
