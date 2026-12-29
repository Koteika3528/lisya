"""Прямые вызовы Windows: окна, клавиатура, касания, корзина."""
import ctypes as C, os, time
from ctypes import wintypes as W
u, k, dwm, sh32 = C.windll.user32, C.windll.kernel32, C.windll.dwmapi, C.windll.shell32
for f, r, a in (
    (u.GetForegroundWindow, W.HWND, []), (u.GetWindow, W.HWND, [W.HWND, W.UINT]), (u.GetTopWindow, W.HWND, [W.HWND]),
    (u.FindWindowExW, W.HWND, [W.HWND, W.HWND, W.LPCWSTR, W.LPCWSTR]),
    (u.FindWindowW, W.HWND, [W.LPCWSTR, W.LPCWSTR]), (u.MonitorFromWindow, C.c_void_p, [W.HWND, W.DWORD]),
    (u.GetWindowLongPtrW, C.c_ssize_t, [W.HWND, C.c_int]),
    (u.SetWindowLongPtrW, C.c_ssize_t, [W.HWND, C.c_int, C.c_ssize_t]),
    (u.SetWindowPos, W.BOOL, [W.HWND, W.HWND] + [C.c_int] * 4 + [W.UINT]),
    (k.OpenProcess, W.HANDLE, [W.DWORD, W.BOOL, W.DWORD]), (k.CloseHandle, W.BOOL, [W.HANDLE]),
    (k.QueryFullProcessImageNameW, W.BOOL, [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)]),
    (dwm.DwmGetWindowAttribute, C.c_long, [W.HWND, W.DWORD, C.c_void_p, W.DWORD]),
    (u.PostMessageW, W.BOOL, [W.HWND, W.UINT, W.WPARAM, W.LPARAM]), (u.ShowWindow, W.BOOL, [W.HWND, C.c_int]),
    (u.SetForegroundWindow, W.BOOL, [W.HWND]), (u.IsWindow, W.BOOL, [W.HWND])
):
    f.restype = r
    f.argtypes = a


def title(h):
    n = u.GetWindowTextLengthW(W.HWND(h))
    b = C.create_unicode_buffer(n + 1)
    u.GetWindowTextW(W.HWND(h), b, n + 1)
    return b.value


def cls(h):
    b = C.create_unicode_buffer(128)
    u.GetClassNameW(W.HWND(h), b, 128)
    return b.value


def pid(h):
    p = W.DWORD()
    u.GetWindowThreadProcessId(W.HWND(h), C.byref(p))
    return p.value
_ex = {}


def exe(p):
    if p in _ex and time.time() - _ex[p][1] < 120:
        return _ex[p][0]
    h = k.OpenProcess(0x1000, False, p)
    r = ''
    if h:
        b = C.create_unicode_buffer(1024)
        n = W.DWORD(1024)
        r = b.value if k.QueryFullProcessImageNameW(h, 0, b, C.byref(n)) else ''
        k.CloseHandle(h)
    _ex[p] = (r, time.time())
    return r


def rect(h):
    r = W.RECT()
    if dwm.DwmGetWindowAttribute(h, 9, C.byref(r), C.sizeof(r)):
        u.GetWindowRect(W.HWND(h), C.byref(r))
    return [r.left, r.top, r.right - r.left, r.bottom - r.top]


def usual(h):
    """обычное окно программы, а не служебное"""
    if not u.IsWindowVisible(W.HWND(h)) or not title(h):
        return False
    c = W.DWORD()
    dwm.DwmGetWindowAttribute(h, 14, C.byref(c), 4)
    if c.value or u.GetWindowLongPtrW(h, -20) & 0x80 or u.GetWindow(h, 4) and not u.GetWindowLongPtrW(h, -20) & 0x40000:
        return False
    return cls(h) not in (
        'Progman', 'WorkerW', 'Shell_TrayWnd', 'Windows.UI.Core.CoreWindow', 'Xaml_WindowedPopupClass'
    ) and title(h) != 'Лися'


def top():
    """окна сверху вниз"""
    o = []
    fg = u.GetForegroundWindow()
    T = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

    def cb(h, l):
        if usual(h):
            e = exe(pid(h))
            a = os.path.splitext(os.path.basename(e))[0] or '?'
            t = title(h)
            o.append(
                {
                    'id': h, 'title': t, 'app': t if a == 'ApplicationFrameHost' else a, 'exe': e, 'focus': h == fg,
                    'min': bool(u.IsIconic(W.HWND(h)))
                }
            )
        return True
    u.EnumWindows(T(cb), 0)
    return o


def state():
    """то же, что даёт расширение GNOME: указатель, экран и окно впереди"""
    p = W.POINT()
    u.GetCursorPos(C.byref(p))
    m = [0, 0, u.GetSystemMetrics(0), u.GetSystemMetrics(1)]
    w = next((x for x in top() if not x['min']), None)
    fg = u.GetForegroundWindow()
    if fg and cls(fg) not in ('Progman', 'WorkerW') and not usual(fg) and title(fg) != 'Лися' and rect(fg)[2] >= m[2] and rect(fg)[3] >= m[3]:
        w = {'id': fg, 'title': title(fg), 'app': os.path.basename(exe(pid(fg)))}
    if w:
        r = rect(w['id'])
        z = bool(u.IsZoomed(W.HWND(w['id'])))
        w = {
            'id': w['id'], 'title': w['title'], 'cls': w['app'],
            'full': r[0] <= m[0] and r[1] <= m[1] and r[2] >= m[2] and r[3] >= m[3] and not (
                z and u.GetWindowLongPtrW(w['id'], -16) & 0xC00000 == 0xC00000
            ),
            'max': z, 'f': r, 'b': r
        }
    return {'p': [p.x, p.y], 'm': m, 'w': w}


def toast():
    """всплывшее уведомление Windows: оно рисуется поверх всех, и Лисе за ним стоять незачем"""
    h = None
    while True:
        h = u.FindWindowExW(None, h, 'Windows.UI.Core.CoreWindow', None)
        if not h:
            return None
        if title(h) in ('Новое уведомление', 'New notification') and u.IsWindowVisible(W.HWND(h)):
            c = W.DWORD()
            dwm.DwmGetWindowAttribute(h, 14, C.byref(c), 4)
            r = rect(h)
            if not c.value and r[2] > 100 and r[3] > 40:
                return r


class LII(C.Structure):
    _fields_ = [('n', W.UINT), ('t', W.DWORD)]


def idle():
    l = LII(C.sizeof(LII), 0)
    u.GetLastInputInfo(C.byref(l))
    return ((k.GetTickCount() - l.t) & 0xFFFFFFFF) / 1000


def desktop_host():
    h = u.FindWindowW('Progman', None)
    d = u.FindWindowExW(h, None, 'SHELLDLL_DefView', None)
    w = None
    while not d:
        w = u.FindWindowExW(None, w, 'WorkerW', None)
        if not w:
            return None
        d = u.FindWindowExW(w, None, 'SHELLDLL_DefView', None)
    return u.FindWindowExW(d, None, 'SysListView32', None)


def front(h):
    if u.IsIconic(W.HWND(h)):
        u.ShowWindow(h, 9)
    u.SetForegroundWindow(h)
    time.sleep(.05)
    # Windows не даёт чужой программе вывести окно вперёд, пока не нажат Alt; пустая клавиша внутри не даёт Alt открыть меню
    if u.GetForegroundWindow() != h:
        for v, f in ((0x12, 0), (0xE8, 0), (0xE8, 2), (0x12, 2)):
            u.keybd_event(v, 0, f, 0)
        u.SetForegroundWindow(h)
        time.sleep(.05)


def write(t):
    """набрать текст буквами, без буфера обмена"""
    b = t.replace('\r', '').encode('utf-16-le')
    for i in range(0, len(b), 2):
        c = b[i] | b[i + 1] << 8
        if c == 10:
            key(13)
            key(13, True)
            continue
        for f in (4, 6):
            u.SendInput(1, C.byref(IN(1, IU(k=KI(0, c, f, 0, 0)))), C.sizeof(IN))
        time.sleep(.004)
# --- клавиатура

class KI(C.Structure):
    _fields_ = [('vk', W.WORD), ('sc', W.WORD), ('fl', W.DWORD), ('t', W.DWORD), ('x', C.c_size_t)]


class MI(C.Structure):
    _fields_ = [('dx', W.LONG), ('dy', W.LONG), ('d', W.DWORD), ('fl', W.DWORD), ('t', W.DWORD), ('x', C.c_size_t)]


class IU(C.Union):
    _fields_ = [('k', KI), ('m', MI)]


class IN(C.Structure):
    _fields_ = [('type', W.DWORD), ('u', IU)]
VK = {
    'ctrl': 0x11, 'control': 0x11, 'alt': 0x12, 'shift': 0x10, 'win': 0x5B, 'super': 0x5B, 'enter': 0x0D,
    'return': 0x0D, 'esc': 0x1B, 'escape': 0x1B, 'tab': 9, 'space': 0x20, 'backspace': 8, 'delete': 0x2E, 'del': 0x2E,
    'insert': 0x2D, 'home': 0x24, 'end': 0x23, 'pgup': 0x21, 'pageup': 0x21, 'pgdn': 0x22, 'pagedown': 0x22,
    'left': 0x25, 'up': 0x26, 'right': 0x27, 'down': 0x28, '+': 0xBB, '-': 0xBD, 'plus': 0xBB, 'minus': 0xBD,
    ',': 0xBC, '.': 0xBE, 'printscreen': 0x2C, **{f'f{i}': 0x6F + i for i in range(1, 25)}
}
EXT = {0x5B, 0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28}


def key(v, up=False):
    i = IN(1, IU(k=KI(v, u.MapVirtualKeyW(v, 0), (2 if up else 0) | (1 if v in EXT else 0), 0, 0)))
    u.SendInput(1, C.byref(i), C.sizeof(IN))


def keys(combo):
    c = [VK.get(x.strip().lower()) or ord(x.strip().upper()[0]) for x in combo.split('+') if x.strip()]
    for v in c:
        key(v)
        time.sleep(.02)
    time.sleep(.04)
    for v in reversed(c):
        key(v, True)
        time.sleep(.02)
# --- касание: запасной способ, указатель потом возвращается на место

class PI(C.Structure):
    _fields_ = [
        ('type', C.c_int), ('id', W.UINT), ('frame', W.UINT), ('fl', W.UINT), ('src', W.HANDLE), ('hw', W.HWND),
        ('px', W.POINT), ('hm', W.POINT), ('pr', W.POINT), ('hr', W.POINT), ('t', W.DWORD), ('hist', W.UINT),
        ('d', C.c_int32), ('ks', W.DWORD), ('perf', C.c_uint64), ('btn', C.c_int)
    ]


class TI(C.Structure):
    _fields_ = [
        ('p', PI), ('fl', C.c_int), ('mask', C.c_int), ('rc', W.RECT), ('rr', W.RECT), ('ori', C.c_uint),
        ('prs', C.c_uint)
    ]


def tap(x, y):
    p = W.POINT()
    u.GetCursorPos(C.byref(p))
    global _ti
    if '_ti' not in globals():
        _ti = u.InitializeTouchInjection(1, 3)
    x, y = int(x), int(y)
    t = TI()
    t.p.type = 2
    t.p.px = W.POINT(x, y)
    t.mask = 7
    t.rc = W.RECT(x - 2, y - 2, x + 2, y + 2)
    t.ori = 90
    t.prs = 32000
    ok = True
    for fl in (0x10000 | 2 | 4, 0x40000):
        t.p.fl = fl
        ok = u.InjectTouchInput(1, C.byref(t)) and ok
        time.sleep(.07)
    if not ok:  # касаний нет (удалённый стол): обычный щелчок
        u.SetCursorPos(x, y)
        [u.SendInput(1, C.byref(IN(0, IU(m=MI(0, 0, 0, f, 0, 0)))), C.sizeof(IN)) for f in (2, 4)]
        time.sleep(.05)
    u.SetCursorPos(p.x, p.y)
# --- корзина

class FO(C.Structure):
    _fields_ = [
        ('h', W.HWND), ('f', W.UINT), ('a', W.LPCWSTR), ('b', W.LPCWSTR), ('fl', C.c_ushort), ('any', W.BOOL),
        ('m', C.c_void_p), ('t', W.LPCWSTR)
    ]


def recycle(p):
    b = C.create_unicode_buffer(p + '\0\0')
    o = FO(None, 3, C.cast(b, W.LPCWSTR), None, 0x40 | 0x10 | 4 | 0x400, 0, None, None)
    r = sh32.SHFileOperationW(C.byref(o))
    return r == 0 and not o.any


def through(h, on):
    s = u.GetWindowLongPtrW(h, -20)
    n = s | 0x20 if on else s & ~0x20
    n != s and u.SetWindowLongPtrW(h, -20, n)


def raise_(h):
    u.SetWindowPos(h, W.HWND(-1), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x200)

# --- права администратора: сама Лися с ними, а то, что она открывает, без них

def admin():
    return bool(sh32.IsUserAnAdmin())


def start(target, args=''):
    """открыть от имени обычного рабочего стола: браузеру и играм права администратора ни к чему"""
    if admin():
        import comtypes, comtypes.client
        comtypes.CoInitialize()
        try:
            comtypes.client.GetModule(('{EAB22AC0-30C1-11CF-A7EB-0000C05BAE0B}', 1, 1))
            from comtypes.gen import SHDocVw
            s = comtypes.client.CreateObject(
                '{9BA05972-F6A8-11CF-A442-00A0C90A8F39}', interface=SHDocVw.IShellWindows
            )
            r = s.FindWindowSW(0, 0, 8, 1)
            d = r[1] if isinstance(r, (tuple, list)) else r
            comtypes.client.dynamic.Dispatch(d).Document.Application.ShellExecute(target, args, '', 'open', 1)
            return 'desktop'
        except Exception as e:
            err = e
        C.windll.shell32.ShellExecuteW(
            None, 'open', os.path.join(os.environ['WINDIR'], 'explorer.exe'), f'"{target}"' if not args else args,
            None, 1
        )
        return 'explorer: ' + repr(err)[:200]
    os.startfile(target, 'open', args) if args else os.startfile(target)
    return 'plain'
