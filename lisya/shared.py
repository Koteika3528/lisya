"""Одинаковое для Linux и Windows: файлы, процессы и «руки» отдельным процессом."""
import json, os, queue, shutil, subprocess, sys, threading, time
import psutil
from .common import folder, where, size


class Work:
    def top_processes(self, by='cpu'):
        ps = [p for p in psutil.process_iter(['pid', 'name']) if p.pid]
        for p in ps:
            try:
                p.cpu_percent(None)
            except psutil.Error:
                pass
        time.sleep(.8)
        r = []
        for p in ps:
            try:
                r.append((p.cpu_percent(None) / psutil.cpu_count(), p.memory_info().rss, p.pid, p.info['name']))
            except psutil.Error:
                pass
        r.sort(key=lambda x: -x[by == 'memory'])
        return '\n'.join(f'{n} (номер {i}): процессор {c:.0f}%, память {size(m)}' for c, m, i, n in r[:8])

    def proc_name(self, pid):
        try:
            return f'{psutil.Process(pid).name()} ({pid})'
        except psutil.Error:
            return str(pid)

    def kill_process(self, pid):
        n = self.proc_name(pid)
        p = psutil.Process(pid)
        p.terminate()
        try:
            p.wait(3)
        except psutil.TimeoutExpired:
            p.kill()
        return 'Завершила ' + n

    @staticmethod
    def files(v):
        return [where(x) for x in (v if isinstance(v, list) else str(v).split('\n')) if str(x).strip()]

    def _move1(self, p, d, copy):
        if not os.path.lexists(p):
            return 'нет такого файла'
        t = os.path.join(d, os.path.basename(p)) if os.path.isdir(d) else d
        if os.path.lexists(t):
            a, b = os.path.splitext(t)
            t = a + time.strftime(' %H-%M-%S') + b
        try:
            (shutil.copytree if os.path.isdir(p) else shutil.copy2)(p, t) if copy else shutil.move(p, t)
            return ''
        except (OSError, shutil.Error) as e:
            return str(getattr(e, 'strerror', '') or e)[:120]

    def _where(self, L, to):
        d = where(to)
        if os.path.isdir(folder(to)) and not os.path.isabs(str(to)):
            d = folder(to)
        if (len(L) > 1 or str(to).endswith('/')) and not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)
        return d

    def _all(self, L, f, word):
        R = {p: self._done.pop(p) if p in self._done else f(p) for p in L}
        self._done = {}
        ok = [os.path.basename(p) for p in L if not R[p]]
        bad = [f'{os.path.basename(p)} ({R[p]})' for p in L if R[p]]
        return '. '.join(
            x for x in (
                (word + ': ' + ', '.join(ok)) if ok else '', ('Не вышло: ' + ', '.join(bad)) if bad else ''
            ) if x
        )

    def trash(self, paths):
        L = self.files(paths)
        return self._all(L, self._trash1, 'Убрала в корзину')

    def move_files(self, paths, to, copy=False):
        L = self.files(paths)
        d = self._where(L, to)
        return self._all(L, lambda p: self._move1(p, d, copy), ('Скопировала в ' if copy else 'Переложила в ') + d)

    def disk_usage(self, folder=''):
        """что занимает место: самые большие папки и файлы. Смотрит не дольше 15 секунд, чужое и системное не открывает"""
        from .common import folder as known
        r = known(folder) if folder else os.path.expanduser('~')
        r = r if os.path.isdir(r) else where(folder)
        t = time.time()
        D, F, full = {}, [], True
        if not os.path.isdir(r):
            return 'Нет такой папки: ' + r
        for d, ds, fs in os.walk(r, onerror=lambda e: None):
            if time.time() - t > 15:
                full = False
                break
            ds[:] = [x for x in ds if not os.path.islink(os.path.join(d, x))]
            q = os.path.relpath(d, r).split(os.sep)
            k = os.path.join(r, *q[:3]) if q != ['.'] else r
            for f in fs:
                p = os.path.join(d, f)
                try:
                    st = os.lstat(p)
                    n = st.st_blocks * 512 if hasattr(st, 'st_blocks') else st.st_size
                except OSError:
                    continue
                D[k] = D.get(k, 0) + n
                n > 50e6 and F.append((n, p, st.st_mtime))
        F.sort(reverse=True)
        L = sorted(D.items(), key=lambda x: -x[1])[:8]
        return f'В папке {r} занято {size(sum(D.values()))}' + ('' if full else ' (посмотрела не всё, папка очень большая)') + '\nБольшие папки:\n' + '\n'.join(f'{p}: {size(n)}' for p, n in L) + (
            '\nБольшие файлы:\n' + '\n'.join(
                f'{p} ({size(n)}, {time.strftime("%d.%m.%Y", time.localtime(m))})' for n, p, m in F[:12]
            ) if F else '\nФайлов больше 50 МБ нет'
        )

    def make_folder(self, path):
        p = where(path)
        os.makedirs(p, exist_ok=True)
        return 'Создала папку ' + p
    _done = {}

class Far:
    """руки отдельным процессом: библиотеки доступности не терпят соседства с окном Qt и роняли всю программу"""

    def __init__(self, mod):
        self.mod = mod
        self.p = None
        self.l = threading.Lock()

    def _up(self):
        self.p = subprocess.Popen(
            [sys.executable.replace('pythonw.exe', 'python.exe'), '-m', self.mod],
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
            creationflags=0x08000000 if os.name == 'nt' else 0
        )
        q = self.q = queue.Queue()
        o = self.p.stdout

        def rd():
            for l in o:
                q.put(l)
            q.put('')
        threading.Thread(target=rd, daemon=True).start()

    def __getattr__(self, n):
        def f(*a):
            with self.l:
                for _ in range(2):
                    if not self.p or self.p.poll() is not None:
                        self._up()
                    try:
                        self.p.stdin.write(json.dumps([n, a]) + '\n')
                        self.p.stdin.flush()
                        l = self.q.get(timeout=25)
                        if l:
                            return json.loads(l)
                    except (OSError, queue.Empty, ValueError):
                        pass
                    self.p.kill()
                    self.p.wait()
            return None
        return f


def serve(h):
    for l in sys.stdin:
        n, a = json.loads(l)
        try:
            r = getattr(h, n)(*a)
        except Exception:
            r = None
        sys.stdout.write(json.dumps(r) + '\n')
        sys.stdout.flush()
