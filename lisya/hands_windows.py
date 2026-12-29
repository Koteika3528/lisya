"""Глаза и руки в любых окнах Windows: UI Automation. Кнопки нажимаются просьбой к самой программе, мышь не нужна."""
import ctypes, os, re, time
from ctypes import wintypes as W
import comtypes, comtypes.client
try:
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass
comtypes.client.GetModule('UIAutomationCore.dll')
from comtypes.gen import UIAutomationClient as U
from .wapi import desktop_host, exe, top, title
CT = {
    50000: 'кнопка', 50002: 'галочка', 50003: 'список', 50004: 'поле', 50005: 'ссылка', 50007: 'строка',
    50011: 'пункт меню', 50013: 'выбор', 50015: 'ползунок', 50016: 'число', 50019: 'вкладка', 50024: 'строка',
    50029: 'строка', 50031: 'кнопка', 50030: 'поле'
}
TX = {50020, 50026, 50037, 50038, 50033}
P = dict(
    rect=30001, type=30003, name=30005, focus=30008, on=30010, cls=30012, off=30022, pwd=30019, val=30045, ro=30046,
    rv=30047, rmin=30049, rmax=30050, tog=30086, sel=30079, inv=30031, hrv=30033, hval=30043, htog=30041, hsel=30036,
    hexp=30028
)


def s(f, d=None):
    try:
        return f()
    except Exception:
        return d


class Hands:
    def __init__(self):
        self.el = {}
        self.inf = {}
        self.a = comtypes.client.CreateObject('{E22AD333-B25F-460C-83D0-0581107395C9}', interface=U.IUIAutomation2)
        s(lambda: setattr(self.a, 'ConnectionTimeout', 2500))
        s(lambda: setattr(self.a, 'TransactionTimeout', 4000))
        self.c = self.a.CreateCacheRequest()
        [self.c.AddProperty(v) for v in P.values()]
        self.c.AutomationElementMode = U.AutomationElementMode_Full
        self.view = self.a.ControlViewCondition

    def g(self, e, k):
        return s(lambda: e.GetCachedPropertyValue(P[k]))

    def box(self, e):
        r = self.g(e, 'rect')
        return tuple(r) if r and len(r) == 4 else (0, 0, 0, 0)

    def all(self, e, cond=None):
        r = s(lambda: e.FindAllBuildCache(U.TreeScope_Descendants, cond or self.view, self.c))
        return [r.GetElement(i) for i in range(min(r.Length, 2500))] if r else []

    def root(self, h):
        return s(lambda: self.a.ElementFromHandleBuildCache(ctypes.c_void_p(h), self.c))

    def pick(self, name, focus=''):
        w = top()
        q = (name or '').lower().strip()
        if q:
            m = [x for x in w if q in x['app'].lower() or q in x['title'].lower()]
            return m[0] if m else None
        return next((x for x in w if x['title'] == focus), w[0] if w else None)

    def look(self, name='', find='', focus=''):
        w = self.pick(name, focus)
        if not w:
            return 'Не вижу такого окна. Есть: ' + ', '.join(f'{x["app"]} «{x["title"][:40]}»' for x in top())
        e = self.root(w['id'])
        L = self.all(e)
        # браузер строит дерево после первой просьбы
        if len(L) < 12 and re.search('chrome|edge|brave|opera|firefox|discord|telegram', w['app'], re.I):
            time.sleep(1)
            L = self.all(e)
        web = re.search('chrome|edge|brave|opera|firefox|browser|vivaldi', w['app'], re.I)
        D = max(
            (
                self.box(x) for x in L if self.g(x, 'type') == 50030 and not self.g(x, 'off') and not str(self.g(x, 'val') or '').startswith(('chrome:', 'about:newtab'))
            ),
            key=lambda b: b[2] * b[3], default=None
        ) if web else None
        U0 = next(
            (
                self.box(x) for x in L if web and self.g(x, 'type') in (50003, 50004) and re.search(
                    'urlbar|omnibox', self.g(x, 'cls') or '', re.I
                )
            ),
            None
        )
        Y0 = max(U0[1] + U0[3] + 12 if U0 else 0, D[1] + 4 if D and D[1] > 30 else 0)
        low = []
        self.bars = set()
        self.el = {}
        self.inf = {}
        out = []
        seen = set()
        f = [x for x in find.lower().split()]
        wx, wy, ww, wh = self.box(e)
        for x in L:
            t, nm = self.g(x, 'type'), ' '.join(re.sub('[\ue000-\uf8ff]', '', self.g(x, 'name') or '').split())[:110]
            b = self.box(x)
            o0 = len(out)
            tb = bool(web and (b[1] + b[3] <= Y0 if Y0 else b[1] < wy + 130))
            if self.g(x, 'off') or b[2] < 2 or b[3] < 2:
                continue
            if t in CT:
                ed = t in (50004, 50030) and self.g(x, 'hval') and not self.g(x, 'ro')
                pw = bool(self.g(x, 'pwd'))
                if t == 50030 and not ed:
                    continue
                if not nm and not ed and t not in (50002, 50015):
                    continue
                k = (CT[t], nm, round(b[1] / 8))
                if k in seen:
                    continue
                seen.add(k)
                seen.add(('т', nm))
                i = len(self.el) + 1
                self.el[i] = x
                self.inf[i] = (t, nm, b, pw)
                kind = 'пароль' if pw else 'переключатель' if t == 50000 and self.g(x, 'htog') else CT[t]
                on = ''
                if self.g(x, 'htog') and self.g(x, 'tog') == 1 or self.g(x, 'hsel') and self.g(x, 'sel'):
                    on = ' (включено)' if t in (50000, 50002, 50013) else ' (выбрано)'
                if t in (50015, 50016) and self.g(x, 'hrv'):
                    lo, hi, v = self.g(x, 'rmin') or 0, self.g(x, 'rmax') or 0, self.g(x, 'rv') or 0
                    on = f' (сейчас {round((v - lo) / (hi - lo) * 100)}%)' if hi > lo else ''
                if ed and not pw and self.g(x, 'val'):
                    on = f' = «{str(self.g(x, "val"))[:60]}»'
                out.append((f'[{i}] {kind} «{nm}»{on}' + ('' if self.g(x, 'on') else ' (недоступно)'), nm.lower()))
                if tb and t in (50004, 50003):
                    self.bars.add(i)
                    out[-1] = (f'[{i}] адресная строка браузера, не трогать', '')
            elif t in TX and len(nm) > 2 and ('т', nm) not in seen:
                seen.add(('т', nm))
                out.append((nm, nm.lower()))
            if tb and len(out) > o0:
                low.append(out.pop())
            if len(out) > 260:
                break
        if web and len(out) < 4:
            out.append(('Страница ещё не прочиталась: wait 3 и посмотри снова, а пока click бесполезен', ''))
        if low:
            out += [('--- Ниже не страница, а кнопки самого браузера:', '')] + low
        Z = [o for o in out if not f or any(x in o[1] for x in f)] or out
        r, z = [], 0
        for o, _ in Z:
            z += len(o) + 1
            if z > 3000:
                r.append(f'... ещё {len(Z) - len(r)}, уточни find')
                break
            r.append(o)
        self.w = w
        return f'Окно {w["app"]} «{w["title"][:80]}»\n' + '\n'.join(r)

    def has(self, n):
        return n in self.el

    def bar(self, n):
        return n in getattr(self, 'bars', ())

    def onbar(self):
        """курсор стоит в адресной строке браузера?"""
        e = s(lambda: self.a.GetFocusedElement())
        return bool(
            e and (
                s(lambda: e.CurrentAutomationId) == 'urlbar-input' or 'Omnibox' in (s(lambda: e.CurrentClassName) or '')
            )
        )

    def label(self, n):
        return self.inf[n][1] if n in self.inf else ''

    def secret(self, n):
        return self.inf[n][3] if n in self.inf else False

    def now(self, n):
        return s(lambda: self.el[n].BuildUpdatedCache(self.c)) or self.el[n]

    def center(self, n):
        """куда на экране прийти нажимать, в точках экрана"""
        if n not in self.el:
            return None
        x, y, w, h = self.box(self.now(n))
        t = self.inf[n][0]
        if w < 2:
            return None
        return (
            x + (w - 30 if t in (50000, 50002) and w > 260 and self.g(self.el[n], 'htog') else min(w / 2, 110)),
            y + h / 2
        )

    def window(self):
        return self.w['id'] if getattr(self, 'w', None) else 0

    def named(self, t):
        return next((i for i, v in self.inf.items() if v[1].lower() == t.lower()), None) or next(
            (i for i, v in self.inf.items() if v[1].lower().startswith(t.lower())), None
        )

    def pat(self, e, i, c):
        return s(lambda: e.GetCurrentPattern(i).QueryInterface(c))

    def press(self, e, t=0):
        """нажать без мыши: у каждого вида кнопок свой способ"""
        T = lambda: (
            lambda p: p and (s(lambda: (p.Toggle(), 1)) is not None)
        )(self.pat(e, 10015, U.IUIAutomationTogglePattern))
        I = lambda: (
            lambda p: p and (s(lambda: (p.Invoke(), 1)) is not None)
        )(self.pat(e, 10000, U.IUIAutomationInvokePattern))
        S = lambda: (
            lambda p: p and (s(lambda: (p.Select(), 1)) is not None)
        )(self.pat(e, 10010, U.IUIAutomationSelectionItemPattern))

        def X():
            p = self.pat(e, 10005, U.IUIAutomationExpandCollapsePattern)
            return p and s(lambda: ((p.Collapse if p.CurrentExpandCollapseState == 1 else p.Expand)(), 1)) is not None

        def L():
            p = self.pat(e, 10018, U.IUIAutomationLegacyIAccessiblePattern)
            return bool(p and s(lambda: p.CurrentDefaultAction) and s(lambda: (p.DoDefaultAction(), 1)) is not None)
        for f in (T, I, L) if t == 50002 else (S, I, L) if t in (50013, 50019) else (I, S, L) if t in (50007, 50024, 50029) else (X, I, L) if t == 50003 else (I, T, X, S, L):
            if f():
                return True
        return False

    def click(self, n):
        return self.press(self.el[n], self.inf[n][0]) if n in self.el else None

    def focus(self, n):
        return s(lambda: (self.el[n].SetFocus(), 1)) is not None if n in self.el else False

    def put(self, n, t):
        p = self.pat(self.el[n], 10002, U.IUIAutomationValuePattern)
        if not p or s(lambda: p.CurrentIsReadOnly):
            return False
        self.focus(n)
        s(lambda: p.SetValue(t))
        time.sleep(.15)
        return (s(lambda: p.CurrentValue) or '').strip() == t.strip()

    def focused(self):
        """что написано в поле, где стоит курсор. None: узнать нельзя"""
        e = s(lambda: self.a.GetFocusedElement())
        if not e or s(lambda: e.CurrentIsPassword):
            return None
        p = self.pat(e, 10014, U.IUIAutomationTextPattern)
        t = s(lambda: p.DocumentRange.GetText(20000)) if p else None
        if t is None:
            p = self.pat(e, 10002, U.IUIAutomationValuePattern)
            t = s(lambda: p.CurrentValue) if p else None
        return None if t is None else ' '.join(t.split())
    # --- ползунки

    def _rv(self, e):
        p = self.pat(e, 10003, U.IUIAutomationRangeValuePattern)
        return p and (s(lambda: p.CurrentMinimum, 0), s(lambda: p.CurrentMaximum, 1), s(lambda: p.CurrentValue, 0))

    def slider(self, n):
        return self._rv(self.el[n]) if n in self.el and self.inf[n][0] in (50015, 50016) else None

    def sbox(self, n):
        return self.box(self.now(n)) if n in self.el else None

    def put_val(self, n, v):
        p = self.pat(self.el[n], 10003, U.IUIAutomationRangeValuePattern)
        return bool(p and s(lambda: (p.SetValue(v), 1)))

    def sndvol(self, pid):
        """ручка в окошке громкости: место на экране"""
        for e in s(
            lambda: (lambda r: [r.GetElement(i) for i in range(r.Length)])(
                self.a.GetRootElement().FindAll(U.TreeScope_Children, self.a.CreatePropertyCondition(30002, pid))
            ),
            []
        ):
            for x in self.all(e, self.a.RawViewCondition):
                b = self.box(x)
                if 'trackbar' in (self.g(x, 'cls') or '') and b[3] > 60:
                    return b

    def find(self, win, word):
        for w in win:
            if self.pick(w):
                self.look(w)
                return next((i for i, v in self.inf.items() if v[0] == 50015 and re.search(word, v[1], re.I)), None)
    # --- панель задач, меню «Пуск», рабочий стол

    def shell(self, names, where='bar', press=False):
        q = [n.lower().strip() for n in names if n]
        u = ctypes.windll.user32
        u.FindWindowW.restype = W.HWND
        roots = []
        if where == 'bar':
            roots = [self.root(h) for h in (u.FindWindowW('Shell_TrayWnd', None),) if h]
        else:
            roots = [
                e for e in s(
                    lambda: (lambda r: [r.GetElement(i) for i in range(r.Length)])(
                        self.a.GetRootElement().FindAllBuildCache(U.TreeScope_Children, self.view, self.c)
                    ),
                    []
                ) if (self.g(e, 'name') or '').lower() in ('пуск', 'start', 'меню "пуск"')
            ]
        best = None
        for r in roots:
            for e in self.all(r):
                n = (self.g(e, 'name') or '').replace('\xa0', ' ').lower().strip()
                b = self.box(e)
                if b[2] < 6 or b[3] < 6 or self.g(e, 'off') or self.g(e, 'type') not in (50000, 50007, 50011, 50024, 50031):
                    continue
                k = 3 if n in q else 2 if any(n.startswith((x + ' ', x + ',', x + ':', x + '\n')) for x in q) else 0
                if k and (not best or k > best[0]):
                    best = (k, e, b)
        if not best:
            return None
        if press:
            self.press(best[1], 50000)
        b = best[2]
        return (b[0] + b[2] / 2, b[1] + b[3] / 2)

    def desktop(self):
        h = desktop_host()
        out = []
        if not h:
            return out
        for e in self.all(self.root(h), self.a.CreatePropertyCondition(30003, 50007)):
            b = self.box(e)
            if b[2] > 10:
                out.append((self.g(e, 'name') or '', b[0] + b[2] / 2, b[1] + b[3] * .36))
        return out
if __name__ == '__main__':
    from .shared import serve
    serve(Hands())
