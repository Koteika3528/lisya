"""Руки Лиси в Linux (GNOME)."""
import configparser, difflib, glob, os, platform, re, shutil, signal, subprocess, time
import psutil
from .common import Files, Web, folder, where, size
from .shared import Work


def sh(*a, t=15, **k):
    return subprocess.run(a, capture_output=True, text=True, timeout=t, **k)


def bg(*a):
    subprocess.Popen(
        a, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
    )
AL = {
    'хром': 'google chrome', 'браузер': 'google chrome', 'гугл': 'google chrome', 'хром': 'google chrome',
    'дискорд': 'discord', 'дс': 'discord', 'терминал': 'terminal', 'консоль': 'terminal', 'проводник': 'nautilus',
    'файлы': 'nautilus', 'настройки': 'settings', 'калькулятор': 'calculator', 'диспетчер задач': 'mission center',
    'телеграм': 'telegram', 'телега': 'telegram', 'стим': 'steam', 'блокнот': 'text editor',
    'текстовый редактор': 'text editor'
}


class OS(Work, Files, Web):
    SHELL = 'bash'

    def __init__(self):
        import locale
        try:
            locale.setlocale(locale.LC_MESSAGES, '')
        except locale.Error:
            pass
        try:
            self.NAME = platform.freedesktop_os_release()['PRETTY_NAME'] + ', GNOME'
        except OSError:
            self.NAME = 'Linux'
    # --- программы

    def apps(self):
        if time.time() - getattr(self, '_t', 0) < 60:
            return self._a
        a = {}
        for d in (
            os.path.expanduser('~/.local/share/applications'), '/usr/local/share/applications',
            '/usr/share/applications', '/var/lib/snapd/desktop/applications',
            '/var/lib/flatpak/exports/share/applications'
        ):
            for f in glob.glob(d + '/*.desktop'):
                i = os.path.basename(f)[:-8]
                if i in a:
                    continue
                c = configparser.RawConfigParser(strict=False, interpolation=None)
                try:
                    c.read(f, encoding='utf-8')
                    e = c['Desktop Entry']
                except Exception:
                    continue
                if e.get('nodisplay', '').lower() == 'true' or e.get('hidden', '').lower() == 'true' or e.get('type') != 'Application':
                    continue
                a[i] = {
                    'id': i,
                    'names': [
                        x for x in (
                            e.get('name'), e.get('name[ru]'), e.get('genericname'), e.get('genericname[ru]'),
                            i.split('.')[-1]
                        ) if x
                    ],
                    'exec': e.get('exec', ''), 'file': f, 'bus': e.get('dbusactivatable', '').lower() == 'true'
                }
                try:  # в Ubuntu переводы названий лежат отдельно от ярлыков
                    from gi.repository import GioUnix
                    t = GioUnix.DesktopAppInfo.new_from_filename(f).get_display_name()
                    a[i]['names'] = [t] + [x for x in a[i]['names'] if x != t]
                except Exception:
                    pass
        self._a, self._t = a, time.time()
        return a

    def find_app(self, name):
        q = name.lower().strip()
        q = AL.get(q, q)
        best = (0, None)
        for a in self.apps().values():
            for k, n in enumerate(a['names']):
                n = n.lower()
                s = 1.0 if n == q else .92 if n.startswith(q) or q.startswith(n) and len(n) > 3 else .85 if q in n else difflib.SequenceMatcher(None, q, n).ratio() * .9
                s -= .03 * (k > 1)
                if s > best[0]:
                    best = (s, a)
        return best[1] if best[0] > .62 else None

    def open_app(self, name):
        a = self.find_app(name)
        if not a:
            if shutil.which(name):
                bg(name)
                return 'Запустила ' + name
            return 'Не нашла программу. Похожие: ' + ', '.join(
                sorted(
                    {x['names'][0] for x in self.apps().values()},
                    key=lambda n: -difflib.SequenceMatcher(None, name.lower(), n.lower()).ratio()
                )[:8]
            )
        ids = lambda: {w['id'] for w in self.wins() or []}
        b = ids()
        n = a['names'][0]
        done, self._clicked = getattr(self, '_clicked', None) == a['id'], None
        if not done:
            self.launch(a)
        for i in range(32):  # ждём само окно, а не верим запуску на слово
            time.sleep(.25)
            w = self.wins()
            if w is None:
                return 'Открыла ' + n
            m = [x for x in w if x['appid'] == a['id'] + '.desktop']
            if m and (m[-1]['id'] not in b or i > 2):
                self.shell('Act', m[-1]['id'], 'show')
                return f'Открыла {n}, окно «{m[-1]["title"]}» на экране'
            if i == 14 and done:
                self.launch(a)
            if ids() - b:
                return 'Открыла ' + n
        return f'Запустила {n}, но окно за 8 секунд не появилось. Посмотри list_windows'

    def launch(self, a):
        from gi.repository import Gio, GLib
        if a.get('bus'):  # gio launch таким программам не успевает передать просьбу показать окно
            try:
                Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
                    a['id'], '/' + a['id'].replace('.', '/').replace('-', '_'), 'org.freedesktop.Application',
                    'Activate', GLib.Variant('(a{sv})', ({},)), None, 0, 9000, None
                )
                return
            except GLib.Error:
                pass
        bg('gio', 'launch', a['file'])

    def units(self):
        o = []
        for l in sh(
            'systemctl', '--user', 'list-units', '--type=scope,service', '--state=running', '--plain', '--no-legend',
            'app-*'
        ).stdout.splitlines():
            u = l.split()[0]
            i = re.sub(
                r'^app-(gnome-|dbus\S*?-)?|(-|@)[0-9a-f]+\.(scope|service)$|@autostart\.service$|\.scope$|\.service$',
                '', u
            ).replace('\\x2d', '-')
            a = next((x for x in self.apps().values() if x['id'] == i or x['id'].startswith(i)), None)
            if a:
                o.append((u, a))
        return o

    def gui(self):
        """запущенные программы: по службам сеанса и по исполняемым файлам"""
        r = {a['id']: (a, [u]) for u, a in self.units()}
        ex = {}
        for a in self.apps().values():
            w = [
                x for x in a['exec'].split() if not x.startswith('%') and '=' not in x and x not in ('env', '/usr/bin/env')
            ]
            if w and os.path.basename(w[0]) not in ('sh', 'bash', 'python3', 'gjs', 'snap', 'flatpak'):
                ex[os.path.basename(os.path.realpath(shutil.which(w[0]) or w[0]))] = a
                ex[os.path.basename(w[0])] = a
        for p in psutil.process_iter(['name', 'exe', 'uids']):
            try:
                if p.info['uids'] and p.info['uids'].real != os.getuid():
                    continue
                a = ex.get(os.path.basename(p.info['exe'] or '')) or ex.get(p.info['name'])
                if a:
                    r.setdefault(a['id'], (a, []))[1].append(p)
            except psutil.Error:
                pass
        return r
    # --- расширение GNOME: тихие снимки и окна; пока не включено, работают запасные пути

    def shell(self, m, *a):
        from gi.repository import Gio, GLib
        try:
            k = open(os.path.expanduser('~/.config/lisya-open/desktop.key')).read().strip()
        except OSError:
            return None
        try:
            return Gio.bus_get_sync(Gio.BusType.SESSION).call_sync(
                'io.github.kotik.Lisya', '/io/github/kotik/Lisya', 'io.github.kotik.Lisya', m,
                GLib.Variant({'Act': '(sts)'}.get(m, '(s)'), (k, *a)), None, Gio.DBusCallFlags.NO_AUTO_START, 6000,
                None
            ).unpack()[0]
        except GLib.Error:
            return None

    def sense(self, full):
        """для Sense: простой, указатель, окно впереди, играет ли что-то"""
        import json
        from gi.repository import Gio, GLib
        b = Gio.bus_get_sync(Gio.BusType.SESSION)
        q = {}

        def c(n, p, i, m, a=None):
            return b.call_sync(n, p, i, m, a, None, Gio.DBusCallFlags.NO_AUTO_START, 1500, None).unpack()
        try:
            q['idle'] = c(
                'org.gnome.Mutter.IdleMonitor', '/org/gnome/Mutter/IdleMonitor/Core', 'org.gnome.Mutter.IdleMonitor',
                'GetIdletime'
            )[0] / 1000
        except GLib.Error:
            pass
        r = self.shell('State')
        q['state'] = json.loads(r) if r else None
        if full:
            q['media'] = []
            for n in c('org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames')[0]:
                if n.startswith('org.mpris.MediaPlayer2.') and 'playerctld' not in n:
                    try:
                        a = c(
                            n, '/org/mpris/MediaPlayer2', 'org.freedesktop.DBus.Properties', 'GetAll',
                            GLib.Variant('(s)', ('org.mpris.MediaPlayer2.Player',))
                        )[0]
                        m = a.get('Metadata', {})
                        q['media'].append(
                            (
                                n[23:], a.get('PlaybackStatus', ''), str(m.get('xesam:title', '')),
                                str(m.get('xesam:url', ''))
                            )
                        )
                    except GLib.Error:
                        pass
        return q
    # --- всё, что можно, делает на виду: приходит и нажимает

    def show(self, name, a, act, clip):
        import json
        r = self.shell('State')
        if not r:
            return
        S = json.loads(r)
        m, w = S['m'], S['w']
        f = lambda p: p and ((p[0] - m[0]) / m[2], (p[1] - m[1]) / m[3])
        go = lambda p: bool(p) and (act(f(p)), True)[1]
        H = self._h()
        if name in ('click', 'fill'):
            q = self.spot(a['number'])
            q and act(q)
        elif name in ('trash', 'move_files', 'make_folder'):
            self.show_files(name, a, act, f)
        elif name == 'open_app':
            x = self.find_app(a.get('name', ''))
            if not x:
                return
            p = H.shell(x['names'])
            if p:
                go(p)
                if not any(y['appid'] == x['id'] + '.desktop' for y in self.wins() or []):
                    self.tap(*f(p))
                    self._clicked = x['id']
                return
            # значка в доке нет: открывает сетку и ищет там
            if go(H.shell(['Показать приложения', 'Show Apps', 'Show Applications'])):
                b = H.shell(['Показать приложения', 'Show Apps', 'Show Applications'])
                b and self.tap(*f(b))
                time.sleep(1.1)
                p = H.shell(x['names'])
                if not p:
                    clip('set', x['names'][0])
                    self.keys('ctrl+v')
                    time.sleep(1.1)
                    p = H.shell(x['names'])
                if p:
                    go(p)
                    self.tap(*f(p))
                    self._clicked = x['id']
                    time.sleep(.3)
                self.overview(False)
        elif name in ('open_url', 'browser_search'):
            if w and re.search('chrom|firefox', w['cls'], re.I):
                go((w['f'][0] + w['f'][2] * .32, w['f'][1] + 60))
            else:
                go(H.shell(['Google Chrome', 'Firefox', 'Chromium']))
        elif name in ('close_app', 'window') and w and a.get('action', 'close') in ('close', 'min', 'max'):
            x = self.find_app(a.get('name', ''))
            n = a.get('name', '').lower()
            if n and n in (w['title'] + ' ' + w['cls']).lower() or x and any(
                y.lower() in w['title'].lower() for y in x['names']
            ):
                go((w['f'][0] + w['f'][2] - {'min': 92, 'max': 57}.get(a.get('action'), 22), w['f'][1] + 22))
        elif name == 'slide':
            self._slid = False
            v = H.slider(a['number'])
            r = v and H.rect(a['number'])
            c = r and self.spot(a['number'])
            if c and w and v[1] > v[0]:
                (x, y, W, _), (fx, _, fw, _) = r
                b = w['b'] if abs(w['b'][2] - fw) < abs(w['f'][2] - fw) else w['f']
                X = lambda u: (b[0] + x - fx + 9 + (W - 18) * u - m[0]) / m[2]
                u0 = (v[2] - v[0]) / (v[1] - v[0])
                self.drag(X(u0), X(max(0, min(100, float(a['percent']))) / 100), c[1], act)
                self._slid = True
        # открывает меню системы и ведёт там ползунок
        elif name in ('volume', 'brightness') and a.get('action') in ('set', 'up', 'down'):
            p = H.shell(['Система', 'System'])
            if not go(p):
                return
            self.tap(*f(p))
            time.sleep(.55)
            q = H.shell_slider(['Громкость', 'Volume'] if name == 'volume' else ['Яркость', 'Brightness'])
            if q:
                (x, y, W, h), v = q
                u0 = (v[2] - v[0]) / ((v[1] - v[0]) or 1)
                u = float(a.get('value') or 50) / 100 if a['action'] == 'set' else u0 + (.1 if a['action'] == 'up' else -.1)
                X = lambda z: (x + 9 + (W - 18) * max(0, min(1, z)) - m[0]) / m[2]
                self.drag(X(u0), X(u), (y + h / 2 - m[1]) / m[3], act)
            time.sleep(.35)
            self.tap(*f(p))
        elif name == 'power':
            go(H.shell(['Система', 'System']))

    def overview(self, on):
        from gi.repository import Gio, GLib
        b = Gio.bus_get_sync(Gio.BusType.SESSION)
        P = lambda m, *v: b.call_sync(
            'org.gnome.Shell', '/org/gnome/Shell', 'org.freedesktop.DBus.Properties', m,
            GLib.Variant('(ss)' if m == 'Get' else '(ssv)', ('org.gnome.Shell', 'OverviewActive', *v)), None, 0, 2000,
            None
        )
        try:
            if P('Get').unpack()[0] != on:
                P('Set', GLib.Variant('b', on))
                time.sleep(.35)
        except GLib.Error:
            self.keys('super')
    # --- окошко терминала: видно, какие команды она выполняет

    TERM = os.path.expanduser('~/.cache/lisya-open/term.log')

    def term(self, where, cmd, act):
        p = getattr(self, '_hold', None)
        new = not (p and p.poll() is None and self._tp.poll() is None)
        if new:
            if not shutil.which('ptyxis'):
                return
            os.makedirs(os.path.dirname(self.TERM), mode=0o700, exist_ok=True)
            open(self.TERM, 'w').close()
            os.chmod(self.TERM, 0o600)
            q = self._h().shell(['Терминал', 'Terminal'])
            r = self.shell('State')
            import json
            if q and r:
                m = json.loads(r)['m']
                act(((q[0] - m[0]) / m[2], (q[1] - m[1]) / m[3]))
            self._hold = subprocess.Popen(['sleep', '3600'])
            self._tp = subprocess.Popen(
                [
                    'ptyxis', '-s', '--', 'sh', '-c',
                    f"printf '\\033]0;Лися работает\\007'; exec tail -n +1 -s .05 --pid={self._hold.pid} -f '{self.TERM}'"
                ],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
            )
            time.sleep(1.3)
        with open(self.TERM, 'a') as f:
            f.write(f'\033[1;38;5;215m{where}\033[0m $ ')
            f.flush()
            d = min(.02, 1.2 / max(1, len(cmd)))
            for c in cmd:
                f.write(c)
                f.flush()
                time.sleep(d)
            f.write('\n')
        return new

    def term_out(self, t):
        if getattr(self, '_hold', None) and self._hold.poll() is None:
            L = t.splitlines()
            with open(self.TERM, 'a') as f:
                f.write('\n'.join(L[:60]) + ('\n...' if len(L) > 60 else '') + '\n\n')

    def term_end(self, sec=9):
        p = getattr(self, '_hold', None)
        if p and p.poll() is None:
            import threading
            self._hold = None
            threading.Timer(sec, lambda: (p.kill(), p.wait(), open(self.TERM, 'w').close())).start()
    # --- своя лапка: виртуальный сенсорный экран. Указатель хозяина не двигается, мышью можно работать одновременно

    def _paw(self):
        from evdev import UInput, AbsInfo, ecodes as e
        if not getattr(self, 'ts', None):
            A = lambda m: AbsInfo(0, 0, m, 0, 0, 0)
            self.ts = UInput(
                {
                    e.EV_KEY: [e.BTN_TOUCH],
                    e.EV_ABS: [
                        (e.ABS_X, A(32767)), (e.ABS_Y, A(32767)), (e.ABS_MT_SLOT, A(4)),
                        (e.ABS_MT_TRACKING_ID, A(65535)), (e.ABS_MT_POSITION_X, A(32767)),
                        (e.ABS_MT_POSITION_Y, A(32767))
                    ]
                },
                name='lisya-touch', input_props=[e.INPUT_PROP_DIRECT]
            )
            self.tid = 0
            time.sleep(.9)
        return self.ts, e

    def _to(self, x, y, first=False):
        t, e = self._paw()
        X, Y = (int(max(0, min(1, v)) * 32767) for v in (x, y))
        if first:
            self.tid = (self.tid + 1) % 60000
            t.write(e.EV_ABS, e.ABS_MT_SLOT, 0)
            t.write(e.EV_ABS, e.ABS_MT_TRACKING_ID, self.tid)
            t.write(e.EV_KEY, e.BTN_TOUCH, 1)
        for c, v in ((e.ABS_MT_POSITION_X, X), (e.ABS_MT_POSITION_Y, Y), (e.ABS_X, X), (e.ABS_Y, Y)):
            t.write(e.EV_ABS, c, v)
        t.syn()

    def _up(self):
        t, e = self._paw()
        t.write(e.EV_ABS, e.ABS_MT_TRACKING_ID, -1)
        t.write(e.EV_KEY, e.BTN_TOUCH, 0)
        t.syn()

    def tap(self, fx, fy):
        self._paw()
        self._to(fx, fy, True)
        time.sleep(.07)
        self._up()
        time.sleep(.09)

    def drag(self, x0, x1, y, act):
        """взять ручку ползунка и вести. Всё в долях экрана"""
        act((x0, y))
        d = .55 + min(1.1, abs(x1 - x0) * 5)
        self._paw()
        act((x0, y, x1, y, d, 'slide', ''), True)
        self._to(x0, y, True)
        time.sleep(.05)
        t0 = time.time()
        while time.time() - t0 < d:
            u = (time.time() - t0) / d
            u = u * u * (3 - 2 * u)
            self._to(x0 + (x1 - x0) * u, y)
            time.sleep(.014)
        self._to(x1, y)
        time.sleep(.1)
        self._up()
        time.sleep(.12)

    def spot(self, number):
        """где на экране эта кнопка, в долях экрана: туда Лися приходит нажимать"""
        import json
        r = self.shell('State')
        e = self._h().rect(number) if r else None
        if not e:
            return None
        s = json.loads(r)
        w = s['w']
        m = s['m']
        (x, y, W, H), (fx, fy, fw, fh) = e
        if not w or fw < 50:
            return None
        # впереди другое окно
        if min(abs(w['b'][2] - fw), abs(w['f'][2] - fw)) > 6:
            return None
        b = w['b'] if abs(w['b'][2] - fw) < abs(w['f'][2] - fw) else w['f']
        k = b[2] / fw
        X = b[0] + (x - fx + (W - 34 if W > 180 and self._h().switch(number) else min(W / 2, 90))) * k
        Y = b[1] + (y - fy + H / 2) * k
        f = w['f']
        return ((X - m[0]) / m[2], (Y - m[1]) / m[3]) if W > 0 and f[0] <= X <= f[0] + f[2] and f[1] <= Y <= f[1] + f[3] else None

    def wins(self):
        import json
        r = self.shell('Windows')
        return None if r is None else [w for w in json.loads(r) if w['title'] != 'Лися']

    def match(self, name):
        q = AL.get(name.lower().strip(), name.lower().strip())
        a = self.find_app(name)
        ws = self.wins() or []
        return [
            w for w in ws if q in w['title'].lower() or q in w['app'].lower() or (
                a and w['appid'] == a['id'] + '.desktop'
            )
        ]

    def window(self, name, action):
        if self.wins() is None:
            return 'Управление окнами заработает после следующего входа в систему'
        m = self.match(name)
        if not m:
            return 'Нет такого окна. ' + self.list_windows()
        self.shell('Act', m[0]['id'], action)
        return {
            'show': 'Показала ', 'min': 'Свернула ', 'max': 'Развернула '
        }[action] + (m[0]['title'] or m[0]['app'])

    def list_windows(self):
        w = self.wins()
        if w is not None:
            return 'Окна:\n' + (
                '\n'.join(
                    f"{x['app']}: {x['title'][:90]}" + (
                        ' (активное)' if x['focus'] else ' (свёрнуто)' if x['min'] else ''
                    ) for x in w
                ) or 'ни одного'
            )
        f = [(a, t, k) for a, t, _, k in self._h().wins() or []]
        return 'Окна:\n' + '\n'.join(
            f'{a}: {t[:90]}' + (' (активное)' if k else '') for a, t, k in f
        ) if f else self.list_programs()

    def list_programs(self):
        return 'Открыты: ' + (', '.join(sorted({a['names'][0] for a, _ in self.gui().values()})) or 'ничего')

    def close_app(self, name):
        m = self.match(name)
        if m:
            for w in m:
                self.shell('Act', w['id'], 'close')
            time.sleep(1.2)
            left = {w['id'] for w in self.wins() or []} & {w['id'] for w in m}
            return 'Закрыла ' + m[0]['app'] if not left else m[0]['app'] + ' ещё открыта, возможно спрашивает про сохранение'
        q = AL.get(name.lower().strip(), name.lower().strip())
        p = {i: a for a, t, i, k in self._h().wins() or [] if q in a.lower() or q in t.lower()}
        if p and self.wins() is None:
            for i in p:
                try:
                    psutil.Process(i).terminate()
                except psutil.Error:
                    pass
            time.sleep(1.5)
            return 'Закрыла ' + ', '.join(set(p.values())) if not any(psutil.pid_exists(i) for i in p) else 'Ещё закрывается'
        a = self.find_app(name)
        g = self.gui()
        x = g.get(a['id']) if a else None
        if not x:
            return 'Такая программа не запущена. ' + self.list_windows()
        ps = [p for p in x[1] if not isinstance(p, str)]
        for p in ps:
            try:
                p.terminate()
            except psutil.Error:
                pass
        for u in x[1]:
            if isinstance(u, str):
                sh('systemctl', '--user', 'stop', '--no-block', u)
        psutil.wait_procs(ps, 4)
        return 'Закрыла ' + a['names'][0] if a['id'] not in self.gui() else a['names'][0] + ' ещё закрывается, возможно спрашивает про сохранение'

    def open_url(self, url):
        u = url if re.match(r'^[a-z][a-z0-9+.-]*:', url) else 'https://' + url
        assert u.startswith(('http://', 'https://')), 'только сайты'
        bg('xdg-open', u)
        r = self.alive(u)
        return 'Открыла ' + u + (
            f'. Но сайт не грузится: {r}. Узнай причину через check_internet и устрани' if r else ''
        )

    def browser_search(self, query, site='google'):
        bg('xdg-open', self.surl(query, site))
        return f'Открыла поиск: {query}'
    # --- сеть

    def gates(self):
        return re.findall(r'via (\d[\d.]+)', sh('ip', '-4', 'route', 'show', 'default').stdout)

    def show_page(self, u):
        bg('xdg-open', u)

    def link(self):
        r = sh('ip', 'route', 'get', '1.1.1.1').stdout
        m = re.search(r'via (\S+)', r)
        a = sh(
            'nmcli', '-t', '-f', 'NAME,DEVICE', 'connection', 'show', '--active'
        ).stdout.split('\n')[0].split(':')[0]
        if not m:
            return 'Сеть не подключена'
        return f'Сеть «{a}», роутер ' + (
            'отвечает' if not sh('ping', '-c1', '-W1', m[1]).returncode else 'не отвечает'
        )

    # --- окна изнутри

    def _h(self):
        if not getattr(self, 'h', None):
            from .shared import Far
            self.h = Far('lisya.hands_linux')
        return self.h

    def look_at_window(self, window='', find=''):
        f = next((w['title'] for w in self.wins() or [] if w['focus']), '')
        return self._h().look(window, find, f)

    def element(self, n):
        return self._h().label(n)

    def click(self, number):
        h = self._h()
        if not h.has(number):
            return 'Нет такого номера, сначала look_at_window'
        # настоящий щелчок надёжнее: многие кнопки на просьбу «нажмись» отвечают согласием и ничего не делают
        q = self.spot(number)
        n = h.label(number)
        if q:
            self.tap(*q)
            r = True
        else:
            r = h.click(number)
            if r == 'focus':
                self.keys('enter')
        time.sleep(1)
        return 'Нажала «' + (n or '') + '». Проверь, что получилось' if r else 'Не нажимается'

    def slide(self, number, percent):
        h = self._h()
        v = h.slider(number)
        if not v:
            return 'Это не ползунок. Сначала look_at_window'
        P = max(0, min(100, float(percent)))
        g = lambda: (lambda q: (q[2] - q[0]) / ((q[1] - q[0]) or 1) * 100)(h.slider(number) or v)
        # мышью вышло неточно или не вышло: доводим
        if abs(g() - P) > 1.5:
            h.put_val(number, v[0] + (v[1] - v[0]) * P / 100)
            time.sleep(.3)
        return f'Передвинула «{h.label(number)}», теперь {round(P if abs(g() - P) <= 2 else g())}%'

    def fill(self, number, text, enter=False, clip=None):
        h = self._h()
        if not h.has(number):
            return 'Нет такого номера, сначала look_at_window'
        if h.secret(number):
            return 'Пароли я не ввожу, пусть хозяин введёт сам'
        if not h.put(number, text):
            if not h.focus(number):
                return 'Поле не принимает ввод'
            time.sleep(.2)
            self.keys('ctrl+a')
            clip('set', text)
            time.sleep(.2)
            self.keys('ctrl+v')
        if enter:
            h.focus(number)
            time.sleep(.25)
            self.keys('enter')
        time.sleep(1.2)
        return 'Ввела' + (' и нажала Enter' if enter else '') + '. Проверь, что получилось'
    # --- состояние

    def system_info(self):
        m, s = psutil.virtual_memory(), psutil.swap_memory()
        o = [
            f'Процессор {psutil.cpu_percent(.6):.0f}%, {psutil.cpu_count()} потоков',
            f'Память: занято {size(m.total - m.available)} из {size(m.total)}, подкачка {size(s.used)}'
        ]
        if shutil.which('nvidia-smi'):
            r = sh(
                'nvidia-smi', '--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total',
                '--format=csv,noheader,nounits'
            ).stdout.strip().split(', ')
            if len(r) == 5:
                o.append(f'Видеокарта {r[0]}: {r[1]}%, {r[2]}°, память {r[3]} из {r[4]} МБ')
        t = psutil.sensors_temperatures()
        c = next((v[0].current for k, v in t.items() if k in ('k10temp', 'coretemp', 'zenpower') and v), None)
        if c:
            o.append(f'Температура процессора {c:.0f}°')
        seen = set()
        for d in psutil.disk_partitions():
            if d.device in seen or 'snap' in d.mountpoint or d.mountpoint.startswith('/boot'):
                continue
            seen.add(d.device)
            u = psutil.disk_usage(d.mountpoint)
            o.append(f'Диск {d.mountpoint}: свободно {size(u.free)} из {size(u.total)}')
        b = psutil.sensors_battery()
        if b:
            o.append(f'Батарея {b.percent:.0f}%' + (', от сети' if b.power_plugged else ''))
        w = sh('nmcli', '-t', '-f', 'NAME,TYPE', 'connection', 'show', '--active').stdout
        w = [l.split(':')[0] for l in w.splitlines() if 'wireless' in l or 'ethernet' in l]
        if w:
            o.append('Сеть: ' + ', '.join(w))
        h = (time.time() - psutil.boot_time()) / 3600
        o.append(f'Работает {h:.1f} ч')
        return '\n'.join(o)
    # --- звук, экран, музыка

    def volume(self, action, value=None):
        S = '@DEFAULT_AUDIO_SINK@'
        if action == 'set' and value is not None:
            sh('wpctl', 'set-volume', S, f'{max(0, min(100, int(value)))}%')
        elif action in ('up', 'down'):
            sh('wpctl', 'set-volume', '-l', '1.0', S, '15%' + ('+' if action == 'up' else '-'))
        elif action in ('mute', 'unmute'):
            sh('wpctl', 'set-mute', S, str(int(action == 'mute')))
        r = sh('wpctl', 'get-volume', S).stdout
        m = re.search(r'[\d.]+', r)
        return f'Громкость {float(m[0]) * 100:.0f}%' + (
            ', звук выключен' if 'MUTED' in r else ''
        ) if m else 'Не вышло: ' + r

    def brightness(self, action, value=None):
        if action != 'get':
            r = sh(
                'brightnessctl', '-q', 'set',
                f'{max(2, int(value or 50))}%' if action == 'set' else '15%+' if action == 'up' else '15%-'
            )
            if r.returncode:
                return 'Не вышло: ' + r.stderr[:200]
        return 'Яркость ' + sh('brightnessctl', '-m').stdout.split(',')[3]

    def media(self, action):
        if action == 'status':
            o = [
                l for l in sh(
                    'playerctl', '-a', 'metadata', '--format', '{{status}}: {{artist}} — {{title}} ({{playerName}})'
                ).stdout.splitlines()
            ]
            return '\n'.join(o).replace('Playing', 'Играет').replace('Paused', 'На паузе').replace('Stopped', 'Остановлено') or 'Сейчас ничего не играет'
        r = sh('playerctl', {'play_pause': 'play-pause'}.get(action, action))
        if r.returncode:
            return 'Сейчас ничего не играет'
        time.sleep(.3)
        return sh('playerctl', 'status').stdout.strip() + ': ' + sh(
            'playerctl', 'metadata', '--format', '{{artist}} {{title}}'
        ).stdout.strip()
    # --- файлы

    def open_path(self, path):
        p = folder(path)
        p = p if os.path.exists(p) else where(path)
        assert os.path.exists(p), 'нет такого файла'
        bg('xdg-open', p)
        return 'Открыла ' + p

    def _trash1(self, p):
        if not os.path.lexists(p):
            return 'нет такого файла'
        r = sh('gio', 'trash', p)
        return r.stderr.strip()[-120:] or 'не вышло' if r.returncode else ''

    def show_files(self, name, a, act, f):
        """подходит к файлу, берёт его и несёт: файл убирается в тот миг, когда она его взяла"""
        L = self.files(a.get('paths') or [])
        self._done = {}
        H = self._h()
        D = os.path.realpath(folder('desktop'))
        files = H.shell(['Файлы', 'Files'])
        if not L:
            files and act(f(files))
            return
        d = '' if name == 'trash' else self._where(L, a['to'])
        one = (lambda p: self._trash1(p)) if name == 'trash' else (lambda p: self._move1(p, d, a.get('copy')))

        def title(p):
            if p.endswith('.desktop'):
                try:
                    from gi.repository import GioUnix
                    return GioUnix.DesktopAppInfo.new_from_filename(p).get_display_name()
                except Exception:
                    pass
            return os.path.basename(p)
        I = H.desktop() or []
        bin_ = next((q[1:] for q in I if q[0] in ('Корзина', 'Trash')), None)
        to = bin_ if name == 'trash' else next(
            (q[1:] for q in I if os.path.realpath(d) == os.path.join(D, q[0])), None
        )
        opened = 0
        for p in L[:10]:
            if not os.path.lexists(p):
                continue
            src = None
            if os.path.realpath(os.path.dirname(p)) == D:
                src = next((f(q[1:]) for q in H.desktop() or [] if q[0] == title(p)), None)
            elif opened < 3:  # лежит в папке: открывает её и находит там
                opened += 1
                bg('nautilus', '--select', p)
                time.sleep(1.8)
                H.look(os.path.basename(os.path.dirname(p)), os.path.basename(p))
                n = H.named(os.path.basename(p))
                src = n and self.spot(n)
            src = src or (files and f(files))
            dst = to or files
            if not src:
                continue
            act(src)
            w = os.path.isdir(p)
            e = one(p)
            self._done[p] = e
            if e or not dst:
                continue
            x, y = f(dst)
            t = .8 + min(1.5, 1.5 * ((src[0] - x) ** 2 + (src[1] - y) ** 2) ** .5)
            act((*src, x, y, t, 'carry', ('/' if w else '') + os.path.basename(p)), True)
            time.sleep(t + .55)
    # --- клавиатура через uinput: работает и в Wayland

    def keys(self, combo):
        from evdev import UInput, ecodes as e
        M = {
            'ctrl': 'LEFTCTRL', 'control': 'LEFTCTRL', 'alt': 'LEFTALT', 'shift': 'LEFTSHIFT', 'super': 'LEFTMETA',
            'win': 'LEFTMETA', 'enter': 'ENTER', 'return': 'ENTER', 'esc': 'ESC', 'escape': 'ESC', 'del': 'DELETE',
            'pgup': 'PAGEUP', 'pgdn': 'PAGEDOWN', '+': 'EQUAL', '-': 'MINUS', 'space': 'SPACE'
        }
        c = [getattr(e, 'KEY_' + M.get(k.strip().lower(), k.strip().upper())) for k in combo.split('+') if k.strip()]
        if not getattr(self, 'ui', None):
            self.ui = UInput({e.EV_KEY: list(range(1, 200))}, name='lisya-keyboard')
            time.sleep(.7)
        for k in c:
            self.ui.write(e.EV_KEY, k, 1)
            self.ui.syn()
            time.sleep(.02)
        time.sleep(.05)
        for k in reversed(c):
            self.ui.write(e.EV_KEY, k, 0)
            self.ui.syn()
            time.sleep(.02)

    def press_keys(self, keys):
        self.keys(keys)
        return 'Нажала ' + keys

    def paste(self):
        time.sleep(.45)
        self.keys('ctrl+v')
        return 'Напечатала'

    def portal_shot(self):
        from gi.repository import Gio, GLib
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        ctx = GLib.MainContext.new()
        ctx.push_thread_default()
        loop = GLib.MainLoop.new(ctx, False)
        res = {}
        try:
            tok = 'lisya%d' % int(time.time() * 1000)
            path = '/org/freedesktop/portal/desktop/request/%s/%s' % (
                bus.get_unique_name()[1:].replace('.', '_'), tok
            )

            def cb(c, s, p, i, n, v):
                res['r'] = v.unpack()
                loop.quit()
            sid = bus.signal_subscribe(
                'org.freedesktop.portal.Desktop', 'org.freedesktop.portal.Request', 'Response', path, None, 0, cb
            )
            bus.call_sync(
                'org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop',
                'org.freedesktop.portal.Screenshot', 'Screenshot',
                GLib.Variant(
                    '(sa{sv})',
                    ('', {'handle_token': GLib.Variant('s', tok), 'interactive': GLib.Variant('b', False)})
                ),
                None, 0, 10000, None
            )
            t = GLib.timeout_source_new_seconds(40)
            t.set_callback(lambda *a: loop.quit())
            t.attach(ctx)
            loop.run()
            bus.signal_unsubscribe(sid)
        finally:
            ctx.pop_thread_default()
        c, d = res.get('r', (1, {}))
        assert c == 0, 'система не дала снять экран'
        return Gio.File.new_for_uri(d['uri']).get_path()

    def screenshot(self, part='all'):
        f = self.shell('Shot') or self.portal_shot()
        from PySide6.QtGui import QImage
        from PySide6.QtCore import QBuffer, QIODevice, Qt
        im = QImage(f)
        os.unlink(f)
        w, h = im.width(), im.height()
        x = {
            'left': (0, 0, w // 2, h), 'right': (w // 2, 0, w - w // 2, h), 'top': (0, 0, w, h // 2),
            'bottom': (0, h // 2, w, h - h // 2), 'center': (w // 4, h // 4, w // 2, h // 2)
        }.get(part)
        im = im.copy(*x) if x else im
        im = im.scaled(1216, 1216, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        b = QBuffer()
        b.open(QIODevice.WriteOnly)
        im.save(b, 'JPG', 88)
        return bytes(b.data())

    def power(self, action):
        if action == 'lock':
            sh('loginctl', 'lock-session')
            return 'Заблокировала'
        bg('systemctl', 'reboot' if action == 'reboot' else 'poweroff')
        return 'Хорошо'

    def run_command(self, command):
        r = sh('bash', '-lc', command, t=60, cwd=os.path.expanduser('~'), stdin=subprocess.DEVNULL)
        o = (r.stdout + ('\n' + r.stderr if r.stderr else '')).strip()
        return f'Код {r.returncode}\n' + (o[:1700] + '\n...\n' + o[-1500:] if len(o) > 3300 else o)
