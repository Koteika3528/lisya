"""Общее для всех систем: настройки, память, файлы, интернет."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from .en import en, CUR
CONF = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~/.config'), 'lisya-open')
UA = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36',
    'Accept-Language': 'ru,en;q=0.7'
}


def load(n, d):
    try:
        return json.load(open(os.path.join(CONF, n), encoding='utf-8'))
    except Exception:
        return d


def save(n, v):
    os.makedirs(CONF, mode=0o700, exist_ok=True)
    p = os.path.join(CONF, n)
    fd = os.open(p + '.new', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(v, f, ensure_ascii=False, indent=1)
    os.replace(p + '.new', p)


def memory():
    return load('memory.json', [])


def remember(f, old=''):
    q = old.lower().strip()
    a = memory()
    m = [x for x in a if x != f and not (q and q in x.lower())]
    save('memory.json', (m + ([f.strip()[:300]] if f.strip() else []))[-60:])
    return len(a) - len(m)
NAMES = {
    'home': ('', ''), 'downloads': ('Загрузки', 'Downloads'), 'documents': ('Документы', 'Documents'),
    'desktop': ('Рабочий стол', 'Desktop'), 'pictures': ('Изображения', 'Pictures'), 'music': ('Музыка', 'Music'),
    'videos': ('Видео', 'Videos')
}


def known(a):
    """настоящее место папки в Windows: рабочий стол бывает и в OneDrive"""
    import winreg
    v = {
        'desktop': 'Desktop', 'documents': 'Personal', 'pictures': 'My Pictures', 'music': 'My Music',
        'videos': 'My Video', 'downloads': '{374DE290-123F-4565-9164-39C4925E467B}'
    }.get(a)
    try:
        return os.path.expandvars(
            winreg.QueryValueEx(
                winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders'
                ),
                v
            )[0]
        )
    except OSError:
        return ''


def folder(n):
    n = (n or 'home').strip()
    k = n.lower()
    for a, b in NAMES.items():
        if k in (a, b[0].lower(), b[1].lower()) and k:
            if a == 'home':
                return os.path.expanduser('~')
            if os.name == 'nt':
                p = known(a)
                if p and os.path.isdir(p):
                    return p
            try:
                for l in open(os.path.expanduser('~/.config/user-dirs.dirs'), encoding='utf-8'):
                    if l.startswith(f'XDG_{"DOWNLOAD" if a == "downloads" else a.upper()}_DIR'):
                        return os.path.expandvars(l.split('"')[1])
            except OSError:
                pass
            for x in b:
                p = os.path.join(os.path.expanduser('~'), x)
                if os.path.isdir(p):
                    return p
    return os.path.expanduser(n)


def where(p):
    p = os.path.expanduser(p)
    if os.path.isabs(p):
        d, b = os.path.split(p)
        if not os.path.isdir(d) and os.path.basename(d) in ('Рабочий стол', 'Desktop'):
            return os.path.join(folder('desktop'), b)
        return p
    h, _, r = p.replace('\\', '/').partition('/')
    return os.path.join(folder(h), r) if r and h.lower() in {
        x.lower() for v in NAMES.values() for x in v
    } | set(NAMES) else os.path.join(folder('desktop'), p)


def system(p):
    """место, где лежит сама система или программы"""
    p = os.path.realpath(where(str(p)))
    b = [
        os.environ.get(x) for x in ('WINDIR', 'ProgramFiles', 'ProgramFiles(x86)', 'ProgramData')
    ] if os.name == 'nt' else ['/usr', '/etc', '/boot', '/var', '/bin', '/lib', '/sbin', '/opt']
    return os.path.dirname(p) == p or any(
        x and (p + os.sep).lower().startswith(x.lower().rstrip(os.sep) + os.sep) for x in b
    )


def size(n):
    for u in ('Б', 'КБ', 'МБ', 'ГБ'):
        if n < 1024 or u == 'ГБ':
            return f'{n:.0f} {u}' if u in 'БКБ' else f'{n:.1f} {u}'
        n /= 1024
SKIP = {'node_modules', '.git', '.cache', '__pycache__', 'AppData', 'snap', '.local', '.config', '.steam'}


class Files:
    def find_files(self, query, folder_='home', folder=None):
        root = globals()['folder'](folder or folder_)
        q = query.lower().replace('*', '').strip()
        w = [x[:-1] if len(x) > 5 else x for x in q.split()]
        out = []
        t = time.time()
        for d, ds, fs in os.walk(root):
            ds[:] = [x for x in ds if x not in SKIP and not x.startswith('.')]
            for x in fs + ds:
                if all(y in x.lower() for y in w):
                    p = os.path.join(d, x)
                    try:
                        s = os.stat(p)
                        out.append((s.st_mtime, p, s.st_size))
                    except OSError:
                        pass
            if time.time() - t > 12 or len(out) > 400:
                break
        out.sort(reverse=True)
        return '\n'.join(
            f'{p} ({size(z)}, {time.strftime("%d.%m.%Y", time.localtime(m))})' for m, p, z in out[:15]
        ) or f'В {root} ничего не нашлось'

    def recent_files(self, folder):
        r = globals()['folder'](folder)
        f = [
            (os.path.getmtime(p), p) for x in os.listdir(r) if not x.startswith('.') and x.lower() not in ('desktop.ini', 'thumbs.db') for p in [os.path.join(r, x)]
        ]
        f.sort(reverse=True)
        return '\n'.join(
            f'{p} ({time.strftime("%d.%m %H:%M", time.localtime(m))})' for m, p in f[:12]
        ) or 'Папка пустая'

    def read_file(self, path):
        with open(where(path), 'rb') as f:
            b = f.read(60000)
        if b'\0' in b[:2000]:
            return 'Это не текстовый файл'
        try:
            return b.decode('utf-8')[:3400]
        except UnicodeDecodeError:
            return b.decode('cp1251', 'replace')[:3400]

    def write_file(self, path, text):
        p = where(path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        old = ''
        if os.path.exists(p):
            import shutil
            b = os.path.join(CONF, 'старые версии')
            os.makedirs(b, exist_ok=True)
            shutil.copy2(p, os.path.join(b, time.strftime('%Y%m%d-%H%M%S ') + os.path.basename(p)))
            old = '. Прежняя версия сохранена'
            for f in sorted(os.listdir(b))[:-60]:
                os.unlink(os.path.join(b, f))
        with open(p, 'w', encoding='utf-8') as f:
            f.write(text)
        return 'Файл готов: ' + p + old
HIST = [
    os.path.expanduser(p) for p in (
        '~/.config/google-chrome', '~/.config/chromium', '~/.config/BraveSoftware/Brave-Browser',
        '~/.config/microsoft-edge', '~/snap/chromium/common/chromium'
    )
] + [os.path.join(os.environ.get('LOCALAPPDATA', '?'), p, 'User Data') for p in ('Google/Chrome', 'Microsoft/Edge', 'BraveSoftware/Brave-Browser')]


class Web:
    def browser_history(self, query='', sort='often'):
        import glob, shutil, sqlite3, tempfile
        q = '%' + re.sub(r'^(https?://)?(www\.)?', '', query.lower().strip()) + '%'
        r = {}
        ff = [
            f for b in (
                os.path.join(os.environ.get('APPDATA', '?'), 'Mozilla/Firefox/Profiles'),
                os.path.expanduser('~/.mozilla/firefox'), os.path.expanduser('~/snap/firefox/common/.mozilla/firefox')
            ) for f in glob.glob(b + '/*/places.sqlite')
        ]
        for f in [f for b in HIST for f in glob.glob(b + '/*/History')] + ff:
            d = tempfile.mkdtemp()
            t = os.path.join(d, 'h')
            try:
                # у Firefox свежее лежит рядом, в -wal
                shutil.copy(f, t)
                f in ff and os.path.exists(f + '-wal') and shutil.copy(f + '-wal', t + '-wal')
                c = sqlite3.connect(t)
                for u, n, k, v in c.execute(
                    (
                        "select url,title,visit_count,last_visit_date+11644473600000000 last_visit_time from moz_places where last_visit_date is not null and" if f in ff else "select url,title,visit_count,last_visit_time from urls where"
                    ) + " (lower(url) like ? or lower(title) like ?) and title!='' order by last_visit_time desc limit 4000",
                    (q, q)
                ):
                    if 'youtube.com' in u and not re.search(r'/(watch|playlist|@|channel|c/|shorts)', u):
                        continue
                    if re.search(r'(google|bing|duckduckgo)\.[a-z.]+/search', u) or 'accounts.google' in u:
                        continue
                    m = re.search(r'youtube\.com/watch\?.*?v=([\w-]{11})', u)
                    key = 'https://www.youtube.com/watch?v=' + m[1] if m else u.split('#')[0][:200]
                    o = r.get(key, (0, 0, ''))
                    r[key] = (o[0] + k, max(o[1], v), re.sub(r'^\(\d+\) ', '', n)[:90])
                c.close()
            except Exception:
                pass
            finally:
                shutil.rmtree(d, True)
        L = sorted(r.items(), key=lambda x: (-x[1][0], -x[1][1]) if sort == 'often' else -x[1][1])[:14]
        return '\n'.join(
            f'{t} | открывал {k} раз, последний {time.strftime("%d.%m.%Y", time.localtime(v / 1e6 - 11644473600))} | {u}' for u,
            (k, v, t) in L
        ) or 'В истории браузера такого нет'

    def play_video(self, query=''):
        """находит видео и сразу включает. Без запроса выбирает по тому, что хозяин любит"""
        import random
        q = query.strip()
        if not q:
            h = [l.split(' | ')[0] for l in self.browser_history('youtube.com/watch').split('\n') if ' | ' in l]
            q = re.sub(r'\s*- YouTube$', '', random.choice(h[:8])) if h else random.choice(
                ('interesting video', 'funny animals', 'beautiful nature 4k', 'amazing facts') if en() else (
                    'интересное видео', 'смешные животные', 'красивая природа 4k', 'удивительные факты'
                )
            )
        try:
            s = self.get(self.surl(q, 'youtube'), 4_000_000)
        except Exception:
            s = ''
        L = []
        for v, t in re.findall(
            r'"videoRenderer":\{"videoId":"([\w-]{11})".*?"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"', s
        ):
            if v not in [x[0] for x in L]:
                L.append((v, json.loads(f'"{t}"')))
        if not L:
            r = self.alive('https://www.youtube.com')
            if r:
                return f'YouTube не открывается: {r}. Узнай причину через check_internet и устрани'
            self.browser_search(q, 'youtube')
            return f'Открыла на YouTube поиск «{q}». Выбери видео: look_at_window и click по ссылке с названием'
        v, t = L[0] if query.strip() else random.choice(L[:6])
        r = self.open_url('https://www.youtube.com/watch?v=' + v)
        return f'Включила на YouTube «{t[:100]}»' + (r[r.index('. Но сайт'):] if '. Но сайт' in r else '')

    @staticmethod
    def proxy():
        """системный прокси Windows: браузеры им пользуются, curl сам о нём не знает"""
        try:
            p = urllib.request.getproxies().get('https') or urllib.request.getproxies().get('http')
        except Exception:
            p = None
        return ['-x', p] if p and os.name == 'nt' else []

    def alive(self, url, t=7):
        """отвечает ли сайт: пусто, если да, иначе причина"""
        import shutil, socket, subprocess, urllib.error
        x = shutil.which('curl')  # ходит по сети так же, как браузер, поэтому ответ честнее
        if x:
            r = subprocess.run(
                [x, '-s', '-o', os.devnull, '-m', str(t), '-r', '0-1500', '-A', UA['User-Agent'], *self.proxy(), url],
                creationflags=0x08000000 if os.name == 'nt' else 0
            ).returncode
            return '' if r in (0, 23, 33, 56) else 'адрес не находится' if r == 6 else 'соединение обрывается' if r in (7, 35, 52) else 'не отвечает'
        try:
            urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=t).read(1500)
            return ''
        except urllib.error.HTTPError:
            return ''
        except socket.gaierror:
            return 'адрес не находится'
        except Exception as e:
            r = getattr(e, 'reason', e)
            return 'адрес не находится' if isinstance(r, socket.gaierror) else 'соединение обрывается' if 'reset' in str(r).lower() or 'EOF' in str(r) or 'refused' in str(r) else 'не отвечает'

    def check_internet(self, site=''):
        o = []
        g = [
            n for n,
            u in (
                ('google.com', 'https://www.google.com/generate_204'),
                ('cloudflare.com', 'https://www.cloudflare.com/cdn-cgi/trace')
            ) if not self.alive(u, 5)
        ]
        net = self.link()
        o.append(net)
        o.append(
            'Интернет в целом работает' if g else 'Обычные сайты не открываются: интернета нет или мешает сломанный VPN'
        )
        if site:
            u = site if '://' in site else 'https://' + site
            r = self.alive(u)
            o.append(f'{site}: ' + (r or 'открывается'))
            if r and g:
                o.append('Остальной интернет работает, значит дело в самом сайте или он закрыт провайдером. Скажи об этом хозяину')
        return '\n'.join(o)

    def router(self):
        """находит роутер и открывает его страницу. VPN тоже выглядит шлюзом, поэтому берём первый адрес, у которого есть своя страница"""
        L = [
            g for g in dict.fromkeys(self.gates()) if re.match(
                r'(10|192\.168|172\.(1[6-9]|2\d|3[01])|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.', g
            )
        ]
        if not L:
            return 'Компьютер не подключён к роутеру. Проверь провод или вайфай, а роутер можно вынуть из розетки на 10 секунд и включить снова'
        for g in L:
            for u in (f'http://{g}', f'https://{g}'):
                if self.page(u):
                    self.show_page(u)
                    return f'Открыла страницу роутера {g}. Войди в неё, пароль обычно на наклейке снизу, а перезагрузка в разделе «Система» или «Администрирование». Не выйдет: вынь роутер из розетки на 10 секунд'
        return f'Роутер {L[0]} не отвечает, сама его не перезагружу. Вынь его из розетки на 10 секунд и включи, через пару минут интернет вернётся'

    @staticmethod
    def page(u):
        """отвечает ли адрес в домашней сети. Мимо прокси и VPN, сертификат у роутеров самодельный"""
        import socket
        h = urllib.parse.urlsplit(u)
        try:
            socket.create_connection((h.hostname, 443 if h.scheme == 'https' else 80), 2).close()
            return True
        except OSError:
            return False

    def get(self, u, n=900000):
        import shutil, subprocess
        x = shutil.which('curl')
        if x:
            r = subprocess.run(
                [
                    x, '-sL', '-m', '14', *self.proxy(), '--compressed', '-A', UA['User-Agent'], '-H',
                    'Accept-Language: ' + UA['Accept-Language'], '--proto', '=http,https', '--', u
                ],
                capture_output=True, creationflags=0x08000000 if os.name == 'nt' else 0
            )
            if r.returncode:
                raise OSError(
                    {
                        6: 'адрес не находится', 28: 'сайт не отвечает'
                    }.get(r.returncode, 'соединение обрывается') + ', причину покажет check_internet'
                )
            b = r.stdout[:n]
            m = re.search(rb'charset=["\']?([\w-]+)', b[:3000])
            return b.decode(m[1].decode() if m else 'utf-8', 'replace')
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=14)
        return r.read(n).decode(r.headers.get_content_charset() or 'utf-8', 'replace')

    @staticmethod
    def text(h):
        h = re.sub(r'(?is)<(script|style|noscript|svg|head|nav|footer)\b.*?</\1>', ' ', h)
        h = re.sub(r'(?i)<(br|p|div|li|h\d|tr)\b[^>]*>', '\n', h)
        h = html.unescape(re.sub(r'<[^>]+>', ' ', h))
        return re.sub(r'\n\s*\n+', '\n', re.sub(r'[ \t\xa0]+', ' ', h)).strip()

    def web_search(self, query):
        q = urllib.parse.quote_plus(query)
        try:
            h = self.get('https://html.duckduckgo.com/html/?q=' + q)
            r = re.findall(
                r'(?s)class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', h
            )
            if r:
                return '\n'.join(
                    f'{self.text(t)}: {self.text(s)} ({urllib.parse.unquote(re.sub(r".*uddg=([^&]+).*", r"\1", html.unescape(u)))[:120]})' for u,
                    t, s in r[:6]
                )
        except Exception:
            pass
        h = self.get('https://www.bing.com/search?setlang=' + CUR[0] + '&q=' + q)
        r = re.findall(r'(?s)<li class="b_algo".*?<h2.*?><a[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?<p[^>]*>(.*?)</p>', h)
        return '\n'.join(f'{self.text(t)}: {self.text(s)}' for u, t, s in r[:6]) or 'Поиск ничего не вернул'

    def read_page(self, url):
        return self.text(self.get(url if '://' in url else 'https://' + url))[:3400]

    def weather(self, city):
        g = json.loads(
            self.get(
                'https://geocoding-api.open-meteo.com/v1/search?count=1&language=' + CUR[0] + '&name=' + urllib.parse.quote(city)
            )
        ).get('results')
        if not g:
            return 'Не нашла такой город'
        g = g[0]
        j = json.loads(
            self.get(
                f'https://api.open-meteo.com/v1/forecast?latitude={g["latitude"]}&longitude={g["longitude"]}&current=temperature_2m,weather_code,wind_speed_10m&daily=weather_code,temperature_2m_min,temperature_2m_max,precipitation_probability_max&timezone=auto&forecast_days=4&wind_speed_unit=ms'
            )
        )
        W = lambda c: next(
            n for m,
            n in (
                (0, 'ясно'), (2, 'малооблачно'), (3, 'пасмурно'), (48, 'туман'), (57, 'морось'), (67, 'дождь'),
                (77, 'снег'), (82, 'ливень'), (86, 'снегопад'), (99, 'гроза')
            ) if c <= m
        )
        c, d = j['current'], j['daily']
        td = time.strftime('%Y-%m-%d')
        tm = time.strftime('%Y-%m-%d', time.localtime(time.time() + 86400))
        dn = lambda t: {td: 'Сегодня', tm: 'Завтра'}.get(t, t)
        return f'{g["name"]}, {g.get("country", "")}. Сейчас {c["temperature_2m"]:.0f}°, {W(c["weather_code"])}, ветер {c["wind_speed_10m"]:.0f} м/с\n' + '\n'.join(
            f'{dn(t)}: от {a:.0f}° до {b:.0f}°, {W(w)}, осадки {p}%' for t, a, b, w,
            p in zip(
                d['time'], d['temperature_2m_min'], d['temperature_2m_max'], d['weather_code'],
                d['precipitation_probability_max']
            )
        )

    @staticmethod
    def surl(query, site='google'):
        q = urllib.parse.quote_plus(query)
        return {
            'youtube': 'https://www.youtube.com/results?search_query=' + q,
            'images': 'https://www.google.com/search?udm=2&q=' + q
        }.get(site, 'https://www.google.com/search?q=' + q)
