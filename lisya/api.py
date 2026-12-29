"""Связь с моделью. Подходит любой сервер с OpenAI API: облачный, llama.cpp или Ollama на своём компьютере.

Адрес и название модели лежат в config.json, ключ только в защищённом хранилище системы (связка ключей GNOME, DPAPI в Windows).
Ключ привязан к адресу: сменился сервер, прежний ключ туда не уйдёт."""
import http.client, ipaddress, json, re, socket, ssl, sys, threading, urllib.parse
from . import common
from .servers import Vault


class ApiError(Exception):
    """сервер ответил, но отказал. Текст уже годится, чтобы показать хозяину"""


class KeyVault(Vault):
    A = {'app': 'lisya-open-model'}
    F = 'model.bin'
    LABEL = 'Лися: ключ модели'


def is_local(host):
    """свой компьютер или домашняя сеть: туда можно и без https"""
    if host == 'localhost' or host.endswith('.local'):
        return True
    try:
        a = ipaddress.ip_address(host)
        return a.is_loopback or a.is_private or a.is_link_local
    except ValueError:
        return False


def clean_url(text):
    """приводит к виду https://host/v1 всё, что обычно вставляют: голый адрес, адрес до /chat/completions, лишний слэш"""
    t = text.strip()
    if '://' not in t:
        host = re.split('[/:]', t, maxsplit=1)[0]
        t = ('http://' if is_local(host) else 'https://') + t
    u = urllib.parse.urlsplit(t)
    try:
        bad = u.scheme not in ('http', 'https') or not u.hostname or u.username or u.port == 0
    except ValueError:
        bad = True
    if bad:
        raise ValueError('Адрес не похож на настоящий. Пример: http://127.0.0.1:11434/v1')
    p = re.sub(r'/(chat/completions|completions|models)$', '', u.path.rstrip('/'))
    return f'{u.scheme}://{u.netloc}{p or "/v1"}'


def origin(url):
    u = urllib.parse.urlsplit(url)
    return f'{u.scheme}://{u.netloc}'.lower()


def visible(t):
    """размышления в <think> хозяину не показываем, даже пока они ещё печатаются"""
    return re.sub(r'<think>.*?(</think>|$)', '', t, flags=re.S).lstrip()


class Api:
    # без этого сервер обойдётся: не понял, повторяем просьбу уже без лишнего
    OPTIONAL = ('temperature', 'top_p', 'max_tokens', 'max_completion_tokens')

    def __init__(self, cfg):
        self.cfg = cfg
        self.vault = KeyVault()
        self._key = None
        self.skip = set()
    # --- настройки

    def ready(self):
        return bool(self.cfg.get('url') and self.cfg.get('model'))

    def key(self, url=None):
        """ключ для этого адреса. Хранилище закрыто или пусто: работаем без ключа"""
        if self._key is None:
            try:
                self._key = self.vault.load()
            except Exception:
                self._key = {}
        return self._key.get('key', '') if self._key.get('for') == origin(url or self.cfg.get('url', '')) else ''

    def setup(self, url, model, key=None):
        """key=None оставляет прежний ключ, пустая строка стирает. Возвращает предупреждение или пустую строку"""
        url = clean_url(url)
        key = self.key(url) if key is None else key.strip()
        self._key = {'for': origin(url), 'key': key} if key else {}
        self.cfg.update(url=url, model=model.strip())
        self.skip = set()
        common.save('config.json', self.cfg)
        try:
            self.vault.save(self._key)
        except Exception:
            return 'Хранилище паролей закрыто, ключ не сохранился. До выхода из программы он работает' if key else ''
        return ''

    def forget(self):
        self._key = {}
        self.cfg.update(url='', model='')
        common.save('config.json', self.cfg)
        try:
            self.vault.save({})
        except Exception:
            pass

    def near(self):
        return is_local(urllib.parse.urlsplit(self.cfg.get('url', '')).hostname or '')
    # --- запросы

    def _call(self, method, path, body=None, url=None, key=None, timeout=300):
        url = url or self.cfg['url']
        key = self.key(url) if key is None else key
        u = urllib.parse.urlsplit(url)
        if u.scheme == 'https':
            c = http.client.HTTPSConnection(u.hostname, u.port, timeout=timeout, context=ssl.create_default_context())
        else:
            c = http.client.HTTPConnection(u.hostname, u.port, timeout=timeout)
        h = {'Content-Type': 'application/json', 'User-Agent': 'Lisya'}
        if key:
            h['Authorization'] = 'Bearer ' + key
        c.request(method, u.path + path, None if body is None else json.dumps(body, ensure_ascii=False).encode(), h)
        return c, c.sock

    @staticmethod
    def _why(r):
        b = r.read(20000).decode('utf-8', 'replace')
        try:
            e = json.loads(b).get('error')
            return str(e.get('message') if isinstance(e, dict) else e or b)
        except (ValueError, AttributeError):
            return b

    @staticmethod
    def _refuse(status, why):
        if status in (401, 403):
            return 'Сервер модели не принял ключ. Проверь его в «Подключить модель…»'
        if status == 404:
            return 'На этом адресе нет такой модели. Проверь адрес и название в «Подключить модель…»'
        if status == 429:
            return 'Сервер модели просит подождать: кончился лимит или деньги на счёте'
        if re.search(r'support\w* tool|tool\w* (is |are )?not support', why, re.I):
            return 'Эта модель не умеет пользоваться инструментами. Выбери другую, с поддержкой tools'
        if re.search(r'context|too long|exceed', why, re.I):
            return 'Модели не хватает места для разговора: нужен контекст от 16 тысяч токенов'
        return f'Сервер модели ответил {status}: ' + ' '.join(why.split())[:160]

    def models(self, url, key=None):
        """какие модели есть на сервере. Не все серверы их перечисляют"""
        url = clean_url(url)
        c, _ = self._call('GET', '/models', url=url, key=key, timeout=12)
        try:
            r = c.getresponse()
            if r.status != 200:
                raise ApiError(self._refuse(r.status, self._why(r)))
            j = json.loads(r.read())
            return sorted(str(m['id']) for m in j.get('data') or [])
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ApiError('По этому адресу отвечает что-то другое, не OpenAI API')
        finally:
            c.close()

    def check(self, url, model, key=None):
        """короткая проверка из окна настроек: модель отвечает и принимает инструменты"""
        t = Api({'url': clean_url(url), 'model': model.strip()})
        t._key = {'for': origin(t.cfg['url']), 'key': self.key(t.cfg['url']) if key is None else key.strip()}
        tool = {
            'type': 'function', 'function': {
                'name': 'wave', 'description': 'Помахать', 'parameters': {'type': 'object', 'properties': {}}
            }
        }
        return t.chat([{'role': 'user', 'content': 'Скажи: готова'}], [tool], n=200)

    def _body(self, msgs, tools, n):
        def one(m):
            m = {k: v for k, v in m.items() if k not in ('_check', 'reasoning_content')}
            if 'image' in self.skip and isinstance(m.get('content'), list):
                m['content'] = '[Снимок экрана ты посмотреть не можешь: эта модель не понимает картинки. Возьми look_at_window]'
            return m
        b = {
            'model': self.cfg['model'], 'messages': [one(m) for m in msgs], 'stream': True, 'temperature': .25,
            'top_p': .9, 'max_tokens': n
        }
        if tools:
            b['tools'] = tools
        if 'max_tokens' in self.skip and 'max_completion_tokens' not in self.skip:
            b['max_completion_tokens'] = n
        return {k: v for k, v in b.items() if k not in self.skip}

    def _adapt(self, body, status, why):
        """сервер ругается на необязательный параметр или на картинку: запоминаем и пробуем без них"""
        if status not in (400, 422, 500, 501):
            return False
        for p in self.OPTIONAL:
            if p in body and re.search(rf'(?<!\w){p}(?!\w)', why):
                self.skip.add(p)
                return True
        pic = any(isinstance(m.get('content'), list) for m in body['messages'])
        if pic and 'image' not in self.skip and re.search('image|vision|multimodal|content', why, re.I):
            self.skip.add('image')
            return True
        return False

    def chat(self, msgs, tools=None, on_text=None, stop=None, n=4000, timeout=None):
        """возвращает (текст, вызовы инструментов, размышления)"""
        # своя модель без видеокарты первый раз читает описание инструментов несколько минут
        timeout = timeout or (900 if self.near() else 300)
        for _ in range(6):
            b = self._body(msgs, tools, n)
            c, sock = self._call('POST', '/chat/completions', b, timeout=timeout)
            done = threading.Event()
            if stop:
                threading.Thread(target=self._cut, args=(stop, done, sock), daemon=True).start()
            try:
                r = c.getresponse()
                if r.status == 200:
                    return self._read(r, on_text, stop)
                why = self._why(r)
                if not self._adapt(b, r.status, why):
                    raise ApiError(self._refuse(r.status, why))
            except (OSError, http.client.HTTPException, ValueError):
                if stop and stop.is_set():
                    raise InterruptedError
                raise
            finally:
                done.set()
                c.close()
        raise ApiError('Сервер модели не понимает мои просьбы')

    @staticmethod
    def _cut(stop, done, sock):
        """хозяин нажал «Остановить», а модель ещё молчит: рвём соединение, не дожидаясь ответа"""
        while not done.wait(.2):
            if stop.is_set():
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                    if sys.platform == 'win32':  # Windows от shutdown не просыпается, нужно закрыть само соединение
                        socket.close(sock.detach())
                except OSError:
                    pass
                return

    def _read(self, r, on_text, stop):
        txt, idea, calls = '', '', []

        def take(d):
            nonlocal txt, idea
            idea += d.get('reasoning_content') or d.get('reasoning') or ''
            if d.get('content'):
                txt += d['content']
                v = visible(txt)
                v and on_text and on_text(v)
            for t in d.get('tool_calls') or []:
                f = t.get('function') or {}
                i = t.get('index')
                k = next((x for x in calls if x['i'] == i), None) if i is not None else None
                # некоторые серверы нумеруют все вызовы нулём: новый id значит новый вызов
                if k is None or t.get('id') and k['id'] and t['id'] != k['id'] and f.get('name'):
                    k and k.update(i=None)
                    k = {'i': i, 'id': '', 'name': '', 'args': ''}
                    calls.append(k)
                k['id'] = t.get('id') or k['id']
                k['name'] += f.get('name') or ''
                a = f.get('arguments') or ''
                k['args'] += a if isinstance(a, str) else json.dumps(a, ensure_ascii=False)
        if 'json' in (r.getheader('Content-Type') or ''):  # сервер не умеет присылать по кусочкам
            j = json.loads(r.read())
            take((j.get('choices') or [{}])[0].get('message') or {})
        else:
            for line in r:
                if stop and stop.is_set():
                    raise InterruptedError
                if not line.startswith(b'data:') or line[5:].strip() in (b'', b'[DONE]'):
                    continue
                j = json.loads(line[5:])
                if j.get('error'):
                    e = j['error']
                    raise ApiError('Модель сбилась: ' + str(e.get('message') if isinstance(e, dict) else e)[:160])
                take((j.get('choices') or [{}])[0].get('delta') or {})
        if stop and stop.is_set():
            raise InterruptedError
        return visible(txt), [
            {
                'id': k['id'] or f'call_{n}', 'type': 'function',
                'function': {'name': k['name'], 'arguments': k['args'] or '{}'}
            } for n, k in enumerate(calls) if k['name']
        ], idea
