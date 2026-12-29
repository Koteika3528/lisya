"""Глаза и руки в любых окнах Linux: через дерево доступности (AT-SPI), работает и в Wayland."""
import time
import gi
gi.require_version('Atspi', '2.0')
from gi.repository import Atspi
R = Atspi.Role
ST = Atspi.StateType
CL = {
    R.PUSH_BUTTON: 'кнопка', R.TOGGLE_BUTTON: 'переключатель', R.LINK: 'ссылка', R.CHECK_BOX: 'галочка',
    R.RADIO_BUTTON: 'выбор', R.COMBO_BOX: 'список', R.MENU_ITEM: 'пункт меню', R.CHECK_MENU_ITEM: 'пункт меню',
    R.MENU: 'меню', R.PAGE_TAB: 'вкладка', R.LIST_ITEM: 'строка', R.ENTRY: 'поле', R.PASSWORD_TEXT: 'пароль',
    R.SPIN_BUTTON: 'число', R.SLIDER: 'ползунок', R.ICON: 'значок', R.TABLE_CELL: 'ячейка', R.TREE_ITEM: 'строка'
}
for n, v in (('SWITCH', 'переключатель'), ('PUSH_BUTTON_MENU', 'кнопка')):
    if hasattr(R, n):
        CL[getattr(R, n)] = v
TX = {R.LABEL, R.HEADING, R.PARAGRAPH, R.STATIC, R.TEXT, R.STATUS_BAR, R.ALERT, R.DIALOG}
FR = {R.FRAME, R.DIALOG, R.WINDOW, R.ALERT, R.FILE_CHOOSER}
Atspi.set_timeout(800, 1500)


def s(f, d=None):
    try:
        return f()
    except Exception:
        return d


def kids(n):
    for i in range(min(s(n.get_child_count, 0) or 0, 400)):
        c = s(lambda: n.get_child_at_index(i))
        if c:
            yield c


def text(n):
    t = (s(n.get_name) or '').strip()
    if not t:
        x = s(n.get_text_iface)
        if x:
            t = (s(lambda: Atspi.Text.get_text(x, 0, 160)) or '').strip()
    return ' '.join((t or (s(n.get_description) or '')).replace('\ufffc', ' ').split())[:110]


class Hands:
    def __init__(self):
        self.el = {}

    def frames(self):
        for a in kids(Atspi.get_desktop(0)):
            n = s(a.get_name) or ''
            if n in (
                'gnome-shell', 'Лися', 'ibus-extension-gtk3', 'mutter-x11-frames'
            ) or 'xdg-desktop-portal' in n or n.startswith(('gsd-', 'ibus')):
                continue
            for f in kids(a):
                if s(f.get_role) in FR:
                    st = s(f.get_state_set)
                    if st and st.contains(ST.SHOWING):
                        yield n, f, st.contains(ST.ACTIVE)

    def title(self, f):
        return s(f.get_name) or ''

    def pid(self, f):
        return s(f.get_process_id, 0)

    def pick(self, name, focus=''):
        fs = list(self.frames())
        q = (name or '').lower().strip()
        if q:
            m = [f for f in fs if q in f[0].lower() or q in (s(f[1].get_name) or '').lower()]
            if m:
                return m[-1]
        m = [f for f in fs if focus and (s(f[1].get_name) or '') == focus] or [f for f in fs if f[2]]
        return m[-1] if m else fs[-1] if fs and not q else None

    def shell(self, names):
        """кнопка самой системы: значок в доке, в сетке программ, на верхней панели. Возвращает середину в точках экрана"""
        q = [n.lower() for n in names if n]
        best = lab = None
        end = time.time() + 1.5

        def go(n, d):
            nonlocal best, lab
            if best or d > 40 or time.time() > end:
                return
            st = s(n.get_state_set)
            if d > 2 and not (st and st.contains(ST.SHOWING)):
                return
            if (s(n.get_name) or '').strip().lower() in q and s(n.get_role) not in (R.WINDOW, R.FRAME):
                c = s(n.get_component_iface)
                e = s(lambda: Atspi.Component.get_extents(c, Atspi.CoordType.SCREEN)) if c else None
                if e and e.width > 12 and e.height > 12 and e.y >= 0:
                    # в сетке программ виден подписанный значок: сам он над подписью
                    if s(n.get_role) == R.LABEL:
                        lab = lab or (e.x + e.width / 2, e.y - 42)
                    else:
                        best = (e.x + e.width / 2, e.y + e.height / 2)
                    return
            for k in kids(n):
                go(k, d + 1)
        for a in kids(Atspi.get_desktop(0)):
            if s(a.get_name) == 'gnome-shell':
                go(a, 0)
        return best or lab

    def look(self, name='', find='', focus=''):
        f = self.pick(name, focus)
        if not f:
            return 'Не вижу такого окна. Есть: ' + ', '.join(
                sorted({f'{a} «{(s(w.get_name) or "")[:40]}»' for a, w, _ in self.frames()})
            )
        self.el = {}
        self.frame = f[1]
        out = []
        end = time.time() + 9
        w = [x for x in find.lower().split()]
        seen = set()

        def go(n, d, inside):
            if time.time() > end or len(out) > 260 or d > 60:
                return
            r, st = s(n.get_role), s(n.get_state_set)
            if r is None or st is None:
                return
            if not st.contains(ST.SHOWING) and r not in FR and d > 2:
                return
            if r in CL or (r == R.TEXT and st.contains(ST.EDITABLE)):
                t = text(n)
                ed = st.contains(ST.EDITABLE)
                if t or ed or r in (R.CHECK_BOX, R.ENTRY):
                    k = (CL.get(r, 'поле'), t)
                    if k not in seen or ed:
                        seen.add(k)
                        i = len(self.el) + 1
                        self.el[i] = n
                        on = ' (включено)' if st.contains(ST.CHECKED) or st.contains(ST.PRESSED) or (
                            r == R.PAGE_TAB and st.contains(ST.SELECTED)
                        ) else ''
                        dis = ' (недоступно)' if not st.contains(ST.SENSITIVE) else ''
                        if r == R.SLIDER:
                            v = self._val(n)
                            if v and v[1] > v[0]:
                                on += f' (сейчас {round((v[2] - v[0]) / (v[1] - v[0]) * 100)}%)'
                        out.append(
                            (f'[{i}] {"поле" if ed and r != R.PASSWORD_TEXT else k[0]} «{t}»{on}{dis}', t.lower())
                        )
                if r not in (R.COMBO_BOX, R.LIST_ITEM, R.TABLE_CELL, R.PAGE_TAB, R.TREE_ITEM, R.MENU):
                    return
            elif r in TX:
                t = text(n)
                if len(t) > 2 and ('т', t) not in seen:
                    seen.add(('т', t))
                    out.append((t, t.lower()))
            for c in kids(n):
                go(c, d + 1, inside)
        go(f[1], 0, False)
        L = [o for o in out if not w or any(x in o[1] for x in w)] or out
        r, z = [], 0
        for o, _ in L:
            z += len(o) + 1
            if z > 3000:
                r.append(f'... ещё {len(L) - len(r)}, уточни find')
                break
            r.append(o)
        return f'Окно {f[0]} «{(s(f[1].get_name) or "")[:80]}»\n' + '\n'.join(r)

    def row(self, n):
        return s(self.el[n].get_role) in (R.LIST_ITEM, R.TABLE_CELL, R.TREE_ITEM) if n in self.el else False

    def _val(self, e):
        v = s(e.get_value_iface)
        return (
            s(lambda: Atspi.Value.get_minimum_value(v), 0), s(lambda: Atspi.Value.get_maximum_value(v), 1),
            s(lambda: Atspi.Value.get_current_value(v), 0)
        ) if v else None

    def slider(self, n):
        return self._val(self.el[n]) if n in self.el and s(self.el[n].get_role) in (R.SLIDER, R.SPIN_BUTTON) else None

    def put_val(self, n, x):
        v = s(self.el[n].get_value_iface)
        return bool(v and s(lambda: Atspi.Value.set_current_value(v, x)))

    def shell_slider(self, names):
        """ползунок в меню системы: место на экране и значение"""
        q = [n.lower() for n in names]
        end = time.time() + 1.5

        def go(n, d):
            st = s(n.get_state_set)
            if d > 40 or time.time() > end or d > 2 and not (st and st.contains(ST.SHOWING)):
                return
            if s(n.get_role) == R.SLIDER and (s(n.get_name) or '').lower() in q:
                c = s(n.get_component_iface)
                e = s(lambda: Atspi.Component.get_extents(c, Atspi.CoordType.SCREEN))
                v = self._val(n)
                if e and e.width > 40 and v:
                    return (e.x, e.y, e.width, e.height), v
            for k in kids(n):
                r = go(k, d + 1)
                if r:
                    return r
        for a in kids(Atspi.get_desktop(0)):
            if s(a.get_name) == 'gnome-shell':
                return go(a, 0)

    def desktop(self):
        """значки рабочего стола: имя и место на экране"""
        out = []

        def go(n, d):
            t = (s(n.get_name) or '').replace('\u200b', '')
            if d >= 3 and s(n.get_role) == R.FILLER and t:
                c = s(n.get_component_iface)
                e = s(lambda: Atspi.Component.get_extents(c, Atspi.CoordType.SCREEN)) if c else None
                if e and e.width > 30:
                    out.append((t.rsplit(' ', 1)[0], e.x + e.width / 2, e.y + e.height * .36))
                    return
            if d < 8:
                for k in kids(n):
                    go(k, d + 1)
        for a in kids(Atspi.get_desktop(0)):
            if s(a.get_name) == 'gjs':
                for f in kids(a):
                    if (s(f.get_name) or '').startswith('Desktop Icons'):
                        go(f, 0)
        return out

    def switch(self, n):
        return CL.get(s(self.el[n].get_role)) in ('переключатель', 'галочка') if n in self.el else False

    def named(self, t):
        return next((i for i, e in self.el.items() if text(e).lower() == t.lower()), None) or next(
            (i for i, e in self.el.items() if text(e).lower().startswith(t.lower())), None
        )

    def has(self, n):
        return n in self.el

    def wins(self):
        return [(a, s(f.get_name) or '', self.pid(f), k) for a, f, k in self.frames()]

    def rect(self, n):
        """место элемента и самого окна в координатах окна"""

        def g(e):
            c = s(e.get_component_iface)
            r = s(lambda: Atspi.Component.get_extents(c, Atspi.CoordType.WINDOW)) if c else None
            return (r.x, r.y, r.width, r.height) if r else None
        a, b = (g(self.el[n]), g(self.frame)) if n in self.el else (None, None)
        return (a, b) if a and b else None

    def label(self, n):
        return text(self.el[n]) if n in self.el else ''

    def click(self, n):
        e = self.el.get(n)
        if not e:
            return None
        a = s(e.get_action_iface)
        k = s(e.get_n_actions, 0) if a else 0
        for i in range(k or 0):
            if (s(lambda: e.get_action_name(i)) or '').lower() in (
                'click', 'press', 'jump', 'activate', 'toggle', 'open', 'clickancestor', 'select', ''
            ):
                if s(lambda: e.do_action(i)):
                    return True
        if k and s(lambda: e.do_action(0)):
            return True
        return 'focus' if s(e.grab_focus) else False

    def focus(self, n):
        e = self.el.get(n)
        return bool(e and s(e.grab_focus))

    def secret(self, n):
        return s(self.el[n].get_role) == R.PASSWORD_TEXT if n in self.el else False

    def put(self, n, t):
        e = self.el[n]
        x = s(e.get_editable_text_iface)
        return bool(x and s(lambda: Atspi.EditableText.set_text_contents(x, t)))

if __name__ == '__main__':
    from .shared import serve
    serve(Hands())
