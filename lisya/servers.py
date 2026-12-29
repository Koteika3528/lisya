"""Серверы хозяина: адреса, логины, пароли и работа по SSH. Одинаково для Linux и Windows."""
import base64, json, os, re, socket, stat, sys, threading, time
from . import common
from .sshrules import hard, readonly


class Vault:
    """список серверов лежит в защищённом хранилище системы: связка ключей GNOME или DPAPI в Windows"""
    A = {'app': 'lisya-open'}
    F = 'servers.bin'
    LABEL = 'Лися: серверы'

    def _schema(s):
        import gi
        gi.require_version('Secret', '1')
        from gi.repository import Secret
        return Secret, Secret.Schema.new(
            'io.github.kotik.Lisya', Secret.SchemaFlags.NONE, {'app': Secret.SchemaAttributeType.STRING}
        )

    def load(s):
        if sys.platform == 'win32':
            try:
                return json.loads(s.dp(open(os.path.join(common.CONF, s.F), 'rb').read(), False))
            except FileNotFoundError:
                return {}
        S, c = s._schema()
        t = S.password_lookup_sync(c, s.A, None)
        return json.loads(t) if t else {}

    def save(s, v):
        t = json.dumps(v, ensure_ascii=False)
        if sys.platform == 'win32':
            os.makedirs(common.CONF, exist_ok=True)
            p = os.path.join(common.CONF, s.F)
            open(p + '.new', 'wb').write(s.dp(t.encode(), True))
            os.replace(p + '.new', p)
            return
        S, c = s._schema()
        if not S.password_store_sync(c, s.A, S.COLLECTION_DEFAULT, s.LABEL, t, None):
            raise OSError('хранилище паролей закрыто')

    @staticmethod
    def dp(b, enc):
        import ctypes as C
        from ctypes import wintypes as W

        class B(C.Structure):
            _fields_ = [('n', W.DWORD), ('p', C.POINTER(C.c_char))]
        i, o = B(len(b), C.create_string_buffer(b, len(b))), B()
        f = getattr(C.windll.crypt32, 'CryptProtectData' if enc else 'CryptUnprotectData')
        if not f(C.byref(i), None, None, None, None, 1, C.byref(o)):
            raise OSError('хранилище паролей не открылось')
        r = C.string_at(o.p, o.n)
        C.windll.kernel32.LocalFree(o.p)
        return r


class Servers:
    def __init__(self):
        self.v = Vault()
        self.c = {}
        self.lock = threading.RLock()

    def all(self):
        return self.v.load()

    def names(self):
        try:
            return [
                f'{n} ({s["user"]}@{s["host"]}' + (
                    f':{s["port"]}' if s['port'] != 22 else ''
                ) + ''.join('; ' + x for x in s.get('notes', [])[-3:]) + ')' for n,
                s in self.all().items()
            ]
        except Exception:
            return []

    def full(self):
        return '\n'.join(
            f'{n}: {s["user"]}@{s["host"]}, порт {s["port"]}, ' + (
                'пароль есть' if s.get('password') else 'пароля нет'
            ) + ('' if s.get('key') else ', входа ещё не было') + ''.join('\n  - ' + x for x in s.get('notes', [])) for n,
            s in self.all().items()
        ) or 'Пока ни одного'

    def find(self, q):
        a = self.all()
        q = (q or '').strip().lower()
        for n, s in a.items():
            if q in (n.lower(), s['host'].lower(), f'{s["user"]}@{s["host"]}'.lower()):
                return n, s
        m = [
            (n, s) for n, s in a.items() if q and (q in n.lower() or any(q in x.lower() for x in s.get('notes', [])))
        ]
        return m[0] if len(m) == 1 else (None, None)

    @staticmethod
    def parse(host):
        """user@host:port, как люди пишут"""
        m = re.fullmatch(
            r'(?:ssh\s+)?(?:([\w.-]+)@)?([A-Za-z0-9.\-]+|[0-9a-fA-F:]+:[0-9a-fA-F:]+)(?::(\d+))?', host.strip()
        )
        return m and (m[1], m[2], m[3])

    def save(self, name='', host='', user='', password='', port=0, new_name='', rekey=False):
        """новый сервер или правка известного: меняется только то, что назвали"""
        n, old = self.find(name)
        if not old and host:  # за одним адресом бывает несколько машин на разных портах
            p = self.parse(host)
            q = int(port or p and p[2] or 22)
            n, old = next(
                ((k, v) for k, v in self.all().items() if p and v['host'].lower() == p[1].lower() and v['port'] == q),
                (None, None)
            )
        s = dict(old or {'user': 'root', 'port': 22, 'password': '', 'notes': []})
        if host:
            p = self.parse(host)
            if not p:
                return 'Адрес не похож на настоящий: ' + host
            if p[1] != s.get('host'):
                s['host'] = p[1]
                s.pop('key', None)
            user = user or p[0] or ''
            port = port or int(p[2] or 0)
        if not s.get('host'):
            return 'Нет адреса. Спроси у хозяина адрес сервера'
        was = f'{old["host"]}:{old["port"]}' if old else ''
        s.update({k: v for k, v in (('user', user), ('port', int(port or 0)), ('password', password)) if v})
        if rekey:
            s.pop('key', None)
        if was and was != f'{s["host"]}:{s["port"]}':
            s['notes'] = (s.get('notes', []) + ['раньше был ' + was])[-14:]
        c, e = self.open_(s)
        k = (new_name or n or name or s['host']).strip()[:40]
        s.pop('_new', None)
        if c:
            c.close()
            r = f'Запомнила «{k}»: {s["user"]}@{s["host"]}, вход проверила'
        elif 'не принял' in e:
            if old and old.get('key'):
                return f'Новые данные для «{n}» не подошли ({e}), оставила прежние'
            s['password'] = ''
            r = f'Запомнила «{k}», но {e}. Пароль не сохранила, спроси верный'
        elif 'ключ сервера' in e:
            return 'ключ сменился: ' + e
        elif 'нужен пароль' in e:
            r = f'Запомнила «{k}» без пароля: нужен пароль'
        else:
            r = f'Запомнила «{k}» со всеми данными, но сейчас {e}. Вход проверю при первом подключении'
        a = self.all()
        n and a.pop(n, None)
        a[k] = s
        self.v.save(a)
        self.drop(n)
        self.drop(k)
        return r

    def note(self, server, fact, instead_of=''):
        a = self.all()
        n, s = self.find(server)
        if not n:
            return 'Такого сервера не знаю'
        if s.get('password') and s['password'] in fact:
            return 'Пароли в заметки не пишу, для них server_save'
        q = instead_of.lower().strip()
        L = [x for x in s.get('notes', []) if x != fact and not (q and q in x.lower())]
        s['notes'] = (L + ([fact.strip()[:240]] if fact.strip() else []))[-14:]
        a[n] = s
        self.v.save(a)
        return f'Записала про «{n}»'

    def remove(self, q):
        n, s = self.find(q)
        if not n:
            return 'Такого сервера не знаю'
        a = self.all()
        a.pop(n)
        self.v.save(a)
        self.drop(n)
        return 'Забыла сервер ' + n

    def drop(self, n):
        c = self.c.pop(n, None)
        if c:
            c.close()

    def open_(self, s):
        """соединение; отпечаток сервера запоминаем при первом входе и потом сверяем до отправки пароля"""
        import paramiko
        t = None
        try:
            k = socket.create_connection((s['host'], s['port']), 12)
            t = paramiko.Transport(k)
            t.banner_timeout = 20
            t.start_client(timeout=15)
            fp = t.get_remote_server_key()
            f = fp.get_name() + ' ' + fp.get_base64()
            if not s.get('key'):
                s['key'] = f
                s['_new'] = True
            elif s['key'] != f:
                t.close()
                return None, 'ключ сервера не совпал с запомненным. Пароль не отправлен. Если сервер переустанавливали, его надо добавить заново'
            if s.get('password'):
                try:
                    t.auth_password(s['user'], s['password'])
                except paramiko.BadAuthenticationType:
                    t.auth_interactive(s['user'], lambda a, b, q: [s['password']] * len(q))
            else:
                ok = False
                for n in ('id_ed25519', 'id_ecdsa', 'id_rsa'):
                    p = os.path.expanduser('~/.ssh/' + n)
                    if os.path.exists(p) and not ok:
                        try:
                            t.auth_publickey(s['user'], paramiko.PKey.from_path(p))
                            ok = True
                        except Exception:
                            pass
                if not ok:
                    t.close()
                    s.pop('_new', None) and s.pop('key', None)
                    return None, 'нужен пароль: своего ключа для этого сервера у компьютера нет'
            t.set_keepalive(20)
            return t, ''
        except paramiko.AuthenticationException:
            e = 'сервер не принял логин или пароль'
        except (socket.timeout, TimeoutError):
            e = 'сервер не отвечает'
        except socket.gaierror:
            e = 'адрес не находится'
        except ConnectionRefusedError:
            e = 'порт закрыт, SSH там не слушает'
        except Exception as x:
            e = f'не вышло подключиться: {type(x).__name__} {str(x)[:120]}'
        if t:
            t.close()
        if s.pop('_new', None):
            s.pop('key', None)
        return None, e

    def get(self, q):
        n, s = self.find(q)
        if not n:
            return None, None, 'Такого сервера не знаю. Знаю: ' + (
                ', '.join(self.names()) or 'ни одного, добавь через server_save'
            )
        t = self.c.get(n)
        if not t or not t.is_active():
            t, e = self.open_(s)
            if e:
                return None, None, f'{n}: {e}'
            if s.pop('_new', None):
                a = self.all()
                a[n] = s
                self.v.save(a)
            self.c[n] = t
        return t, s, n

    def run(self, server, command, seconds=60):
        with self.lock:
            t, s, n = self.get(server)
            if not t:
                return n
            pw = s.get('password') or ''
            su = bool(re.search(r'\bsudo\b', command)) and s['user'] != 'root' and pw
            cmd = command
            # пароль для sudo идёт через askpass: первой строкой ввода, в тексте команды и в списке процессов его нет, самой команде он не достаётся

            if su:
                cmd = "IFS= read -r LISYA_PW; export LISYA_PW; D=$(mktemp -d) && printf '#!/bin/sh\\nprintf \"%%s\\\\n\" \"$LISYA_PW\"\\n' > $D/a && chmod 700 $D/a && export SUDO_ASKPASS=$D/a; trap 'rm -rf $D' EXIT; sudo() { [ \"$1\" = -n ] && shift; command sudo -A \"$@\"; }\n" + command
            c = t.open_session(timeout=15)
            c.set_combine_stderr(True)
            c.exec_command(cmd)
            if su:
                c.sendall((pw + '\n').encode())
            c.shutdown_write()
            b = b''
            end = time.time() + max(5, min(900, int(seconds)))
            while True:
                if c.recv_ready():
                    b = (b + c.recv(65536))[-400000:]
                    continue
                if c.exit_status_ready() and not c.recv_ready():
                    break
                if time.time() > end:
                    c.close()
                    return f'{n}: не уложилась в {seconds} с. Успела вывести:\n' + self.cut(b, pw)
                time.sleep(.05)
            r = c.recv_exit_status()
            c.close()
            return f'{n}, код {r}\n' + (self.cut(b, pw) or '(без вывода)')

    @staticmethod
    def cut(b, pw):
        o = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', b.decode('utf-8', 'replace')).replace('\r', '').strip()
        o = o.replace(pw, '•••') if len(pw) > 3 else o
        return o if len(o) < 3300 else o[:1300] + '\n...вырезано...\n' + o[-1900:]

    def copy(self, server, local, remote, up):
        import paramiko
        with self.lock:
            t, s, n = self.get(server)
            if not t:
                return n
            f = paramiko.SFTPClient.from_transport(t)
            try:
                if up:
                    p = common.where(local)
                    if not os.path.isfile(p):
                        return 'Нет такого файла: ' + p
                    r = remote or os.path.basename(p)
                    if r.startswith('~/'):
                        r = r[2:]
                    try:
                        if stat.S_ISDIR(f.stat(r).st_mode):
                            r = r.rstrip('/') + '/' + os.path.basename(p)
                    except OSError:
                        pass
                    f.put(p, r)
                    return f'Отправила на {n}: {f.normalize(r)} ({common.size(os.path.getsize(p))})'
                r = remote[2:] if remote.startswith('~/') else remote
                p = os.path.join(
                    common.folder('downloads'), os.path.basename(r)
                ) if not local else common.where(local)
                p = os.path.join(p, os.path.basename(r)) if os.path.isdir(p) else p
                if os.path.exists(p):
                    a, b = os.path.splitext(p)
                    p = a + time.strftime(' %H-%M-%S') + b
                f.get(r, p)
                return f'Скачала с {n}: {p} ({common.size(os.path.getsize(p))})'
            finally:
                f.close()
