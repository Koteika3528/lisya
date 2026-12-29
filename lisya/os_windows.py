"""Руки Лиси в Windows 10 и 11."""
import ctypes, difflib, json, os, platform, re, shutil, subprocess, sys, threading, time, urllib.parse
import psutil
from . import wapi
from .common import CONF, Files, Web, folder, where, size
from .shared import Far, Work
NW = 0x08000000


def sh(*a, t=15, **k):
    return subprocess.run(
        a, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=t, stdin=subprocess.DEVNULL,
        creationflags=NW, **k
    )


def ps(c, t=20):
    return sh(
        'powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command',
        '$ProgressPreference="SilentlyContinue";[Console]::OutputEncoding=[Text.Encoding]::UTF8;' + c, t=t
    )
AL = {
    'хром': ['google chrome'], 'браузер': ['google chrome', 'microsoft edge', 'firefox'], 'гугл': ['google chrome'],
    'дискорд': ['discord'], 'дс': ['discord'], 'телеграм': ['telegram'], 'телега': ['telegram'], 'стим': ['steam'],
    'эдж': ['microsoft edge'], 'калькулятор': ['калькулятор', 'calculator'],
    'calculator': ['calculator', 'калькулятор'], 'ворд': ['word'], 'эксель': ['excel'], 'фотошоп': ['photoshop'],
    'код': ['visual studio code']
}
SP = {
    'настройки': ('Параметры', 'ms-settings:', 'SystemSettings'),
    'параметры': ('Параметры', 'ms-settings:', 'SystemSettings'),
    'settings': ('Параметры', 'ms-settings:', 'SystemSettings'),
    'проводник': ('Проводник', 'explorer.exe', 'explorer'), 'файлы': ('Проводник', 'explorer.exe', 'explorer'),
    'диспетчер задач': ('Диспетчер задач', 'taskmgr.exe', 'taskmgr'),
    'блокнот': ('Блокнот', 'notepad.exe', 'notepad'),
    'панель управления': ('Панель управления', 'control.exe', 'explorer'),
    'терминал': ('Windows PowerShell', 'powershell.exe', 'powershell'),
    'консоль': ('Командная строка', 'cmd.exe', 'cmd'), 'командная строка': ('Командная строка', 'cmd.exe', 'cmd')
}
EN = {
    'Параметры': 'Settings', 'Проводник': 'File Explorer', 'Диспетчер задач': 'Task Manager', 'Блокнот': 'Notepad',
    'Панель управления': 'Control Panel', 'Командная строка': 'Command Prompt'
}
SP.update(
    {
        e: SP[r] for e,
        r in {
            'file explorer': 'проводник', 'explorer': 'проводник', 'files': 'проводник', 'my computer': 'проводник',
            'task manager': 'диспетчер задач', 'notepad': 'блокнот', 'control panel': 'панель управления',
            'terminal': 'терминал', 'powershell': 'терминал', 'console': 'консоль', 'command prompt': 'консоль',
            'cmd': 'консоль', 'windows settings': 'настройки', 'system settings': 'настройки'
        }.items()
    }
)
AL.update(
    {
        'browser': AL['браузер'], 'chrome': ['google chrome'], 'edge': ['microsoft edge'],
        'vscode': ['visual studio code'], 'vs code': ['visual studio code']
    }
)


class OS(Work, Files, Web):
    SHELL = 'powershell'

    def __init__(self):
        b = int(platform.version().split('.')[-1] or 0)
        self.NAME = f'Windows {11 if b >= 22000 else 10}' + (', права администратора есть' if wapi.admin() else '')
        threading.Thread(target=self.apps, daemon=True).start()

    def _h(self):
        if not getattr(self, 'h', None):
            self.h = Far('lisya.hands_windows')
        return self.h
    # --- программы

    def apps(self):
        if time.time() - getattr(self, '_t', -999) < 600:
            return self._a
        a = {}
        try:
            for x in json.loads(
                ps('Get-StartApps | Select-Object Name,AppID | ConvertTo-Json -Compress', 40).stdout or '[]'
            ):
                a[x['AppID']] = {'id': x['AppID'], 'names': [x['Name']], 'run': ''}
        except Exception:
            pass
        ok = bool(a)
        known = {x['names'][0].lower() for x in a.values()}
        try:
            for x in self.wild():
                if x['names'][0].lower() not in known and x['id'].lower() not in a:
                    a[x['id'].lower()] = x
        except Exception:
            pass
        self._a, self._t = a, time.time() if ok else -999
        return a
    LINKS = {
        'tg': 'Telegram', 'discord': 'Discord', 'whatsapp': 'WhatsApp', 'spotify': 'Spotify', 'steam': 'Steam',
        'viber': 'Viber', 'slack': 'Slack'
    }

    def wild(self):
        """программы, которых нет в меню «Пуск»: портативные и другие сборки. По ссылкам вида tg://, списку установленных, App Paths и запущенным"""
        import winreg as R
        o = []
        W = os.environ.get('WINDIR', r'C:\Windows').lower()
        bad = re.compile(r'unins|setup|update|install|helper|crash|repair|msiexec|rundll', re.I)

        def add(name, p, *more):
            p = os.path.expandvars(p or '').strip()
            m = re.match(r'"([^"]+?\.exe)"|(.+?\.exe)\b', p, re.I)
            p = m and (m[1] or m[2])
            if name and p and os.path.isfile(p) and not p.lower().startswith(W) and not bad.search(os.path.basename(p)):
                o.append({'id': p, 'names': [name, *more], 'run': p, 'exe': os.path.splitext(os.path.basename(p))[0]})

        def val(k, n):
            try:
                return str(R.QueryValueEx(k, n)[0])
            except OSError:
                return ''

        def keys(root, path, flag=0):
            try:
                k = R.OpenKey(root, path, 0, R.KEY_READ | flag)
            except OSError:
                return
            for i in range(R.QueryInfoKey(k)[0]):
                try:
                    n = R.EnumKey(k, i)
                    yield n, R.OpenKey(k, n, 0, R.KEY_READ | flag)
                except OSError:
                    pass
        for s, n in self.LINKS.items():
            for root, path in ((R.HKEY_CURRENT_USER, 'Software\\Classes\\'), (R.HKEY_CLASSES_ROOT, '')):
                try:
                    c = val(R.OpenKey(root, f'{path}{s}\\shell\\open\\command'), '')
                except OSError:
                    continue
                add(n, c, *[os.path.splitext(os.path.basename(c.split('"')[1]))[0]] if '"' in c else [])
        L = {n.lower(): n for n in self.LINKS.values()}
        for p in psutil.process_iter(['name', 'exe']):
            n = os.path.splitext(p.info['name'] or '')[0].lower()
            if n in L:
                add(L[n], '"%s"' % (p.info['exe'] or ''))
        for root, flag in (
            (R.HKEY_CURRENT_USER, 0), (R.HKEY_LOCAL_MACHINE, R.KEY_WOW64_64KEY),
            (R.HKEY_LOCAL_MACHINE, R.KEY_WOW64_32KEY)
        ):
            for n, k in keys(root, r'Software\Microsoft\Windows\CurrentVersion\Uninstall', flag):
                add(val(k, 'DisplayName'), val(k, 'DisplayIcon'))
            for n, k in keys(root, r'Software\Microsoft\Windows\CurrentVersion\App Paths', flag):
                add(os.path.splitext(n)[0], '"%s"' % val(k, '').strip('"'))
        return o

    def find_app(self, name):
        q = name.lower().strip()
        if q in SP:
            n, r, e = SP[q]
            return {'id': r, 'names': [n] + ([EN[n]] if n in EN else []), 'run': r, 'exe': e}
        best = (0, None)
        for w in AL.get(q, [q]):
            for x in self.apps().values():
                n = x['names'][0].lower()
                s = 1.0 if n == w else .92 if n.startswith(w) or w.startswith(n) and len(n) > 3 else .85 if w in n else difflib.SequenceMatcher(None, w, n).ratio() * .9
                if s > best[0]:
                    best = (s, x)
            if best[0] > .9:
                break
        return best[1] if best[0] > .62 else None

    def launch(self, a):
        wapi.start(a['run'] or 'shell:AppsFolder\\' + a['id'])

    def of(self, a, w):
        """это окно этой программы?"""
        n = [x.lower() for x in a['names']]
        return bool(a.get('exe') and w['app'].lower() == a['exe'].lower() and a['exe'] != 'explorer') or w['app'].lower() in n or any(x in w['title'].lower() for x in n) or any(
            w['app'].lower() == x.replace(' ', '') or w['app'].lower() in x.split() for x in n
        )

    def open_app(self, name):
        a = self.find_app(name)
        if not a:
            x = shutil.which(name)
            if x:
                wapi.start(x)
                return 'Запустила ' + name
            return 'Не нашла программу. Похожие: ' + ', '.join(
                sorted(
                    {x['names'][0] for x in self.apps().values()},
                    key=lambda n: -difflib.SequenceMatcher(None, name.lower(), n.lower()).ratio()
                )[:8]
            )
        n = a['names'][0]
        w = [x for x in self.wins() if self.of(a, x)]
        if w and a.get('exe') != 'explorer':
            wapi.front(w[0]['id'])
            return f'{n} уже открыта, показала окно «{w[0]["title"][:80]}»'
        b = {x['id'] for x in self.wins()}
        self.launch(a)
        for i in range(40):
            time.sleep(.25)
            m = [x for x in self.wins() if x['id'] not in b]
            g = [x for x in m if self.of(a, x)] or (m if i > 5 else [])
            if g:
                wapi.front(g[0]['id'])
                return f'Открыла {n}, окно «{g[0]["title"][:80]}» на экране'
        return f'Запустила {n}, но окно за 10 секунд не появилось. Посмотри list_windows'
    # --- окна

    def shell(self, m, *a):
        return json.dumps(wapi.state()) if m == 'State' else None

    def wins(self):
        return wapi.top()

    def match(self, name):
        q = name.lower().strip()
        a = self.find_app(name)
        W = AL.get(q, [q])
        return [
            w for w in self.wins() if any(
                x in w['title'].lower() or x in w['app'].lower() for x in W
            ) or a and self.of(a, w)
        ]

    def window(self, name, action):
        m = self.match(name)
        if not m:
            return 'Нет такого окна. ' + self.list_windows()
        h = m[0]['id']
        {
            'show': lambda: wapi.front(h), 'min': lambda: wapi.u.ShowWindow(h, 6),
            'max': lambda: (wapi.u.ShowWindow(h, 3), wapi.front(h))
        }[action]()
        return {'show': 'Показала ', 'min': 'Свернула ', 'max': 'Развернула '}[action] + m[0]['title'][:80]

    def list_windows(self):
        return 'Окна:\n' + (
            '\n'.join(
                f"{x['app']}: {x['title'][:90]}" + (
                    ' (активное)' if x['focus'] else ' (свёрнуто)' if x['min'] else ''
                ) for x in self.wins()
            ) or 'ни одного'
        )

    def close_app(self, name):
        m = self.match(name)
        if not m:
            return 'Такое окно не открыто. ' + self.list_windows()
        for w in m:
            wapi.u.PostMessageW(w['id'], 0x10, 0, 0)
        time.sleep(1.4)
        left = {w['id'] for w in self.wins()} & {w['id'] for w in m}
        return 'Закрыла ' + m[0]['title'][:80] if not left else m[0]['title'][:80] + ' ещё открыта, возможно спрашивает про сохранение'

    def open_url(self, url):
        x = url if re.match(r'^[a-z][a-z0-9+.-]*:', url) else 'https://' + url
        assert x.startswith(('http://', 'https://')), 'только сайты'
        wapi.start(x)
        r = self.alive(x) and self.shown(x)
        return 'Открыла ' + x + (
            f'. Но сайт не грузится: {r}. Узнай причину через check_internet и устрани' if r else ''
        )
    BR = re.compile('chrome|firefox|edge|brave|opera|browser|vivaldi', re.I)
    BADPAGE = re.compile(
        r"ERR_[A-Z_]{4,}|DNS_PROBE|PR_[A-Z_]+_ERROR|NS_ERROR|Не удается получить доступ|Не удаётся получить доступ|Не удается открыть эту страницу|Веб-страница недоступна|can.t be reached|can.t reach this page|Проблема при загрузке страницы|Problem loading page|соединение было сброшено|connection was reset|Время ожидания (соединения )?истекло|connection has timed out|Попытка соединения не удалась|Unable to connect|Сервер не найден|Server Not Found",
        re.I
    )
    BLANK = re.compile('без имени|без названия|untitled|новая вкладка|new tab|about:|https?:|безымянная', re.I)

    def shown(self, url):
        """наш запрос не прошёл, но у браузера бывает свой прокси или VPN: верим тому, что в его окне. Пусто, если явной ошибки там нет"""
        host = (urllib.parse.urlsplit(url).hostname or '').removeprefix('www.').lower()
        t0 = time.time()
        i = 0
        while time.time() - t0 < 22:
            time.sleep(2)
            i += 1
            w = next((x for x in self.wins() if not x['min'] and self.BR.search(x['app'])), None)
            if not w:
                continue
            n = w['title'].lower().removeprefix('www.')
            if self.BADPAGE.search(w['title']):
                return 'браузер показывает ошибку загрузки'
            # у загруженной страницы свой заголовок, у пустой и сломанной вместо него адрес
            if not self.BLANK.match(n) and not n.startswith(host):
                return ''
            if i % 2:
                continue
            p = str(self._h().look(w['app'], '', w['title']) or '').split('--- Ниже не страница')[0]
            if self.BADPAGE.search(p):
                return 'браузер показывает ошибку загрузки'
            if 'ещё не прочиталась' not in p and p.count('\n') > 5:
                return ''
        return 'страница так и не открылась' if i and w else ''

    def reload(self):
        w = wapi.state()['w']
        ok = bool(w and re.search('chrome|firefox|edge|brave|opera|browser|vivaldi', w['cls'], re.I))
        if ok:
            wapi.keys('f5')
        return ok

    def browser_search(self, query, site='google'):
        wapi.start(self.surl(query, site))
        return f'Открыла поиск: {query}'
    # --- что происходит на компьютере

    def sense(self, full):
        q = {'idle': wapi.idle(), 'state': wapi.state()}
        if full:
            q['media'] = [(n, 'Playing' if s == 4 else 'Paused', t, '') for n, s, t in self.sessions()]
        return q

    def sessions(self, act=None):
        """что играет: общий для Windows список проигрывателей, туда входят и браузеры"""
        import asyncio
        try:
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
        except Exception:
            return []
        async def go():
            m = await M.request_async()
            o = []
            if act:
                s = m.get_current_session()
                return bool(
                    s and await getattr(
                        s,
                        {
                            'play_pause': 'try_toggle_play_pause_async', 'play': 'try_play_async',
                            'pause': 'try_pause_async', 'next': 'try_skip_next_async',
                            'previous': 'try_skip_previous_async', 'stop': 'try_stop_async'
                        }.get(act, 'try_toggle_play_pause_async')
                    )()
                )
            for s in m.get_sessions():
                t = ''
                try:
                    p = await s.try_get_media_properties_async()
                    t = ' — '.join(x for x in (p.artist, p.title) if x)
                except Exception:
                    pass
                n = s.source_app_user_model_id
                o.append(
                    (
                        'firefox' if re.fullmatch(r'[0-9A-F]{16}', n) else n,
                        int(s.get_playback_info().playback_status), t
                    )
                )
            return o
        try:
            return asyncio.run(go())
        except Exception:
            return []

    def media(self, action):
        if action == 'status':
            return '\n'.join(
                f'{"Играет" if s == 4 else "На паузе"}: {t or "без названия"} ({n})' for n, s, t in self.sessions()
            ) or 'Сейчас ничего не играет'
        if not self.sessions(action):
            return 'Сейчас ничего не играет'
        time.sleep(.5)
        return self.media('status')
    # --- всё, что можно, делает на виду

    START = ['Пуск', 'Start']

    def show(self, name, a, act, clip):
        S = wapi.state()
        m, w = S['m'], S['w']
        f = lambda p: p and ((p[0] - m[0]) / m[2], (p[1] - m[1]) / m[3])
        go = lambda p: bool(p) and (act(f(p)), True)[1]
        H = self._h()
        if name in ('click', 'fill'):
            self.up()
            go(H.center(a['number']))
        elif name in ('trash', 'move_files', 'make_folder'):
            self.show_files(name, a, act, f)
        elif name == 'open_app':
            x = self.find_app(a.get('name', ''))
            if not x or go(H.shell(x['names'])):
                return
            if go(H.shell(self.START)):
                wapi.keys('win')
                time.sleep(.9)
                p = H.shell(x['names'], 'start')
                p and go(p)
                wapi.keys('esc')
                time.sleep(.2)
        elif name in ('open_url', 'browser_search', 'play_video'):
            if w and re.search('chrome|firefox|edge|brave|opera', w['cls'], re.I):
                go((w['f'][0] + w['f'][2] * .32, w['f'][1] + 60))
            else:
                go(H.shell(['Google Chrome', 'Microsoft Edge', 'Firefox', 'Opera', 'Brave']))
        elif name in ('close_app', 'window') and a.get('action', 'close') in ('close', 'min', 'max'):
            x = self.match(a.get('name', ''))
            if w and x and x[0]['id'] == w['id']:
                go((w['f'][0] + w['f'][2] - {'min': 115, 'max': 70}.get(a.get('action'), 23), w['f'][1] + 16))
        elif name == 'slide':
            self.up()
            b, v = H.sbox(a['number']), H.slider(a['number'])
            if b and v and v[1] > v[0]:
                self.pull(a['number'], b, (v[2] - v[0]) / (v[1] - v[0]), float(a['percent']) / 100, act, f, v)
        # новое окошко громкости Windows рисует поверх всех программ, и Лисю за ним не видно; прежнее её не закрывает
        elif name == 'volume' and a.get('action') in ('set', 'up', 'down'):
            p = H.shell(
                [
                    'Динамики', 'Наушники', 'Громкость', 'Speakers', 'Headphones', 'Volume', 'Головной телефон',
                    'Выходное аудиоустройство'
                ]
            ) or H.shell(['Системные часы', 'Часы', 'Clock'])
            if not go(p):
                return
            q = subprocess.Popen(['sndvol.exe', '-f', str(int(p[1] - 20) << 16 | int(p[0]))])
            b = None
            for _ in range(12):
                time.sleep(.15)
                b = H.sndvol(q.pid)
                if b:
                    break
            if b:
                u0 = self._vol()
                self._pulled = True
                self.pull(
                    self._vol, b, u0,
                    float(a.get('value') or 50) / 100 if a['action'] == 'set' else u0 + (.15 if a['action'] == 'up' else -.15),
                    act, f
                )
            time.sleep(.35)
            q.poll() is None and q.kill()
        elif name == 'brightness' and a.get('action') in ('set', 'up', 'down'):
            wapi.start('ms-settings:display')
            time.sleep(1.6)
            n = H.find(['Параметры', 'Settings'], 'яркост|brightness')
            if n:
                self.up()
                b, v = H.sbox(n), H.slider(n)
                u0 = (v[2] - v[0]) / ((v[1] - v[0]) or 1)
                self._lit = True
                self.pull(
                    n, b, u0,
                    float(a.get('value') or 50) / 100 if a['action'] == 'set' else u0 + (.15 if a['action'] == 'up' else -.15),
                    act, f, v
                )
        elif name == 'power':
            go(H.shell(self.START))

    def up(self):
        """окно, в котором работает, выводим вперёд"""
        h = self._h().window()
        s = wapi.state()['w']
        if h and wapi.u.IsWindow(h) and (not s or s['id'] != h):
            wapi.front(h)
            time.sleep(.25)

    def pull(self, n, b, u0, u, act, f, v=(0, 1)):
        """ведёт ползунок: Лися едет вместе с ручкой, значение меняется прямо в программе. n: номер ползунка или функция, которая ставит долю"""
        x, y, w, h = b
        u = max(0, min(1, u))
        L = w >= h
        pad = min(10, w * .04) if L else h * .083
        X = (lambda z: (x + pad + (w - 2 * pad) * z, y + h / 2)) if L else (
            lambda z: (x + w / 2, y + h - pad - (h - 2 * pad) * z)
        )
        put = n if callable(n) else lambda z: self._h().put_val(n, v[0] + (v[1] - v[0]) * z)
        a0, a1 = f(X(u0)), f(X(u))
        act(a0)
        d = .6 + min(1.1, (abs(a1[0] - a0[0]) + abs(a1[1] - a0[1])) * 5)
        act((*a0, *a1, d, 'slide', ''), True)
        t0 = time.time()
        while time.time() - t0 < d:
            z = (time.time() - t0) / d
            z = z * z * (3 - 2 * z)
            put(u0 + (u - u0) * z)
            time.sleep(.03)
        put(u)

    def _vol(self, z=None):
        import comtypes
        comtypes.CoInitialize()
        from pycaw.pycaw import AudioUtilities
        v = AudioUtilities.GetSpeakers().EndpointVolume
        if z is not None:
            v.SetMasterVolumeLevelScalar(max(0, min(1, z)), None)
        return v.GetMasterVolumeLevelScalar()

    def _trash1(self, p):
        if not os.path.lexists(p):
            return 'нет такого файла'
        return '' if wapi.recycle(p) and not os.path.lexists(p) else 'не вышло, возможно файл занят'

    def show_files(self, name, a, act, f):
        """подходит к файлу, берёт его и несёт: файл убирается в тот миг, когда она его взяла"""
        L = self.files(a.get('paths') or [])
        self._done = {}
        H = self._h()
        D = {os.path.realpath(x).lower() for x in (folder('desktop'), os.path.expandvars('%PUBLIC%\\Desktop'))}
        files = H.shell(['Проводник', 'File Explorer']) or H.shell(self.START)
        if not L:
            files and act(f(files))
            return
        d = '' if name == 'trash' else self._where(L, a['to'])
        one = (lambda p: self._trash1(p)) if name == 'trash' else (lambda p: self._move1(p, d, a.get('copy')))
        ok = lambda t, p: t.lower() in (os.path.basename(p).lower(), os.path.splitext(os.path.basename(p))[0].lower())
        I = H.desktop() or []
        to = next((q[1:] for q in I if q[0] in ('Корзина', 'Recycle Bin')), None) if name == 'trash' else next(
            (
                q[1:] for q in I if os.path.realpath(d).lower() == os.path.realpath(os.path.join(folder('desktop'), q[0])).lower()
            ),
            None
        )
        n = 0
        for p in L[:10]:
            if not os.path.lexists(p):
                continue
            src = None
            if os.path.realpath(os.path.dirname(p)).lower() in D:
                src = next((f(q[1:]) for q in H.desktop() or [] if ok(q[0], p)), None)
            elif n < 3:
                n += 1
                wapi.start('explorer.exe', f'/select,"{p}"')
                time.sleep(1.8)
                H.look(os.path.basename(os.path.dirname(p)), '')
                i = H.named(os.path.basename(p)) or H.named(os.path.splitext(os.path.basename(p))[0])
                src = i and f(H.center(i))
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
    # --- окошко с командами

    TERM = os.path.join(CONF, 'term.log')

    def term(self, where, cmd, act):
        new = not (getattr(self, '_tp', None) and self._tp.poll() is None)
        if new:
            os.makedirs(CONF, exist_ok=True)
            open(self.TERM, 'w').close()
            si = subprocess.STARTUPINFO()
            si.dwFlags = 1
            si.wShowWindow = 4
            self._tp = subprocess.Popen(
                [
                    os.path.join(os.path.dirname(sys.executable), 'python.exe'),
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), 'term.py'), self.TERM
                ],
                creationflags=0x10, startupinfo=si
            )
            for _ in range(20):  # окно ставим в нижнюю половину экрана: сверху ей надо где-то сидеть
                time.sleep(.08)
                h = next((w['id'] for w in self.wins() if 'Лися работает' in w['title']), None)
                if h:
                    m = wapi.state()['m']
                    wapi.u.SetWindowPos(
                        h, None, int(m[2] * .2), int(m[3] * .42), int(m[2] * .6), int(m[3] * .48), 0x14
                    )
                    break
            time.sleep(.5)
        with open(self.TERM, 'a', encoding='utf-8') as f:
            f.write(f'\033[1;38;5;215m{where}\033[0m> ')
            f.flush()
            d = min(.02, 1.2 / max(1, len(cmd)))
            for c in cmd:
                f.write(c)
                f.flush()
                time.sleep(d)
            f.write('\n')
        self._tg = getattr(self, '_tg', 0) + 1
        return new

    def term_out(self, t):
        if getattr(self, '_tp', None) and self._tp.poll() is None:
            L = t.splitlines()
            with open(self.TERM, 'a', encoding='utf-8') as f:
                f.write('\n'.join(L[:60]) + ('\n...' if len(L) > 60 else '') + '\n\n')

    def term_end(self, sec=9):
        p = getattr(self, '_tp', None)
        g = getattr(self, '_tg', 0)

        def end():
            if getattr(self, '_tg', 0) == g:
                try:
                    p.kill()
                    p.wait()
                    os.unlink(self.TERM)
                except OSError:
                    pass
        if p and p.poll() is None:
            threading.Timer(sec, end).start()
    # --- окна изнутри

    def look_at_window(self, window='', find=''):
        w = wapi.state()['w']
        q = window.lower().strip()
        m = self.match(window) if q else []
        if m and m[0]['min']:
            wapi.front(m[0]['id'])
            time.sleep(.5)
        return self._h().look(m[0]['title'] if m else window, find, w['title'] if w else '')

    def element(self, n):
        return self._h().label(n)

    def click(self, number):
        h = self._h()
        if not h.has(number):
            return 'Нет такого номера, сначала look_at_window'
        if h.bar(number):
            return 'Это адресная строка браузера. Сайт открывай через open_url, поиск через browser_search, видео через play_video'
        n = h.label(number)
        r = h.click(number)
        if not r:
            p = h.center(number)
            if p:
                wapi.tap(*p)
                r = True
        time.sleep(1)
        return 'Нажала «' + (n or '') + '». Проверь, что получилось' if r else 'Не нажимается'

    def slide(self, number, percent):
        h = self._h()
        v = h.slider(number)
        if not v:
            return 'Это не ползунок. Сначала look_at_window'
        P = max(0, min(100, float(percent)))
        g = lambda: (lambda q: (q[2] - q[0]) / ((q[1] - q[0]) or 1) * 100)(h.slider(number) or v)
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
        if h.bar(number):
            return 'Это адресная строка браузера. Сайт открывай через open_url, поиск через browser_search, видео через play_video'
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
    # --- сеть

    def gates(self):
        L = [l.split() for l in sh('route', 'print', '-4', '0.0.0.0').stdout.split('\n')]
        return [
            x[2] for x in sorted(
                (
                    x for x in L if len(x) >= 5 and x[:2] == ['0.0.0.0', '0.0.0.0'] and x[2][:1].isdigit() and x[-1].isdigit()
                ),
                key=lambda x: int(x[-1])
            )
        ]

    def show_page(self, u):
        wapi.start(u)

    def link(self):
        try:
            r = json.loads(
                ps(
                    "$r=Get-NetRoute -DestinationPrefix 0.0.0.0/0 -EA 0|Sort-Object {$_.RouteMetric+$_.ifMetric}|Select-Object -First 1;if($r){@{n=(Get-NetConnectionProfile -InterfaceIndex $r.ifIndex -EA 0).Name;g=$r.NextHop;ok=(Test-Connection $r.NextHop -Count 1 -Quiet)}|ConvertTo-Json -Compress}"
                ).stdout or 'null'
            )
        except Exception:
            r = None
        return f'Сеть «{r["n"]}», роутер ' + ('отвечает' if r['ok'] else 'не отвечает') if r else 'Сеть не подключена'

    # --- состояние

    def system_info(self):
        m, s = psutil.virtual_memory(), psutil.swap_memory()
        o = [
            f'Процессор {psutil.cpu_percent(.6):.0f}%, {psutil.cpu_count()} потоков',
            f'Память: занято {size(m.total - m.available)} из {size(m.total)}, подкачка {size(s.used)}'
        ]
        try:
            import winreg
            o.append(
                'Процессор: ' + winreg.QueryValueEx(
                    winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0'),
                    'ProcessorNameString'
                )[0].strip()
            )
        except OSError:
            pass
        if shutil.which('nvidia-smi'):
            r = sh(
                'nvidia-smi', '--query-gpu=name,utilization.gpu,temperature.gpu,memory.used,memory.total',
                '--format=csv,noheader,nounits'
            ).stdout.strip().split('\n')[0].split(', ')
            if len(r) == 5:
                o.append(f'Видеокарта {r[0]}: {r[1]}%, {r[2]}°, память {r[3]} из {r[4]} МБ')
        else:
            v = ps('(Get-CimInstance Win32_VideoController).Name').stdout.strip().replace('\n', ', ')
            v and o.append('Видеокарта: ' + v)
        for d in psutil.disk_partitions():
            if 'fixed' not in d.opts:
                continue
            try:
                x = psutil.disk_usage(d.mountpoint)
                o.append(f'Диск {d.mountpoint}: свободно {size(x.free)} из {size(x.total)}')
            except OSError:
                pass
        b = psutil.sensors_battery()
        if b:
            o.append(f'Батарея {b.percent:.0f}%' + (', от сети' if b.power_plugged else ''))
        o.append(f'Работает {(time.time() - psutil.boot_time()) / 3600:.1f} ч')
        return '\n'.join(o)

    def volume(self, action, value=None):
        import comtypes
        comtypes.CoInitialize()
        try:
            from pycaw.pycaw import AudioUtilities
            v = AudioUtilities.GetSpeakers().EndpointVolume
            g = lambda: v.GetMasterVolumeLevelScalar()
            if action == 'set' and value is not None:
                v.SetMasterVolumeLevelScalar(max(0, min(100, int(value))) / 100, None)
                self._pulled = False
            elif action in ('up', 'down') and not self.__dict__.pop('_pulled', 0):
                v.SetMasterVolumeLevelScalar(max(0, min(1, g() + (.15 if action == 'up' else -.15))), None)
            elif action in ('mute', 'unmute'):
                v.SetMute(int(action == 'mute'), None)
            return f'Громкость {g() * 100:.0f}%' + (', звук выключен' if v.GetMute() else '')
        except Exception as e:
            return 'Звуковых устройств нет или они не отвечают: ' + str(e)[:80]

    def brightness(self, action, value=None):
        g = lambda: int(
            ps(
                '(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightness -EA 0).CurrentBrightness'
            ).stdout.split()[0] or 0
        )
        try:
            c = g()
        except (IndexError, ValueError):
            return 'У этого экрана яркость из Windows не меняется, только кнопками на мониторе'
        if action != 'get' and not (self.__dict__.pop('_lit', 0) and action != 'set'):
            n = max(2, min(100, int(value or 50) if action == 'set' else c + (15 if action == 'up' else -15)))
            ps(
                f'Invoke-CimMethod -InputObject (Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods) -MethodName WmiSetBrightness -Arguments @{{Timeout=1;Brightness={n}}}'
            )
            time.sleep(.3)
            c = g()
        return f'Яркость {c}%'

    def open_path(self, path):
        p = folder(path)
        p = p if os.path.exists(p) else where(path)
        assert os.path.exists(p), 'нет такого файла'
        wapi.start(p)
        return 'Открыла ' + p

    def keys(self, combo):
        wapi.keys(combo)

    def press_keys(self, keys):
        wapi.keys(keys)
        return 'Нажала ' + keys

    def paste(self):
        if self._h().onbar():
            return 'Курсор сейчас в адресной строке браузера. Сайт открывай через open_url, поиск через browser_search, видео через play_video'
        time.sleep(.45)
        t = ' '.join(getattr(self, 'typed', '').split())
        wapi.keys('ctrl+v')
        time.sleep(.4)
        H = self._h()
        v = H.focused()
        if v is None or not t or t[:200] in v:
            return 'Напечатала' if v else 'Отправила текст в активное окно, но проверить не могу. Посмотри look_at_window'
        wapi.write(self.typed)
        time.sleep(.3)
        v = H.focused() or ''
        return 'Напечатала' if t[:200] in v else 'Текст в поле не появился. Нажми на нужное поле через look_at_window и click и повтори'

    def screenshot(self, part='all'):
        """снимок прямо из памяти экрана: без звука, вспышки и файлов"""
        import mss
        from PySide6.QtGui import QImage
        from PySide6.QtCore import QBuffer, QIODevice, Qt
        with mss.mss() as g:
            s = g.grab(g.monitors[1])
            im = QImage(bytes(s.bgra), s.width, s.height, s.width * 4, QImage.Format_RGB32).copy()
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
            ctypes.windll.user32.LockWorkStation()
            return 'Заблокировала'
        sh('shutdown', '/r' if action == 'reboot' else '/s', '/t', '3')
        return 'Хорошо'

    def run_command(self, command):
        m = re.fullmatch(
            r'\s*(?:powershell|pwsh)(?:\.exe)?(?:\s+-(?:NoProfile|NonInteractive|ExecutionPolicy\s+\w+))*\s+-(?:Command|c)\s+(?:"(.*)"|\'(.*)\'|(.*))\s*',
            command, re.S | re.I
        )
        # уже в PowerShell: вложенный вызов съедает знаки $
        if m:
            command = m[1] or m[2] or m[3]
        r = sh(
            'powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-Command',
            '$ProgressPreference="SilentlyContinue";[Console]::OutputEncoding=[Text.Encoding]::UTF8;' + command, t=60,
            cwd=os.path.expanduser('~')
        )
        o = (r.stdout + ('\n' + r.stderr if r.stderr.strip() else '')).strip()
        return f'Код {r.returncode}\n' + (o[:1700] + '\n...\n' + o[-1500:] if len(o) > 3300 else o)
