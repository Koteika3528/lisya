"""Проверки без экрана и без настоящей модели: python -m unittest discover tests"""
import http.server, json, os, sys, tempfile, threading, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from lisya import common
common.CONF = tempfile.mkdtemp()
from lisya import api, en, lite, servers
from lisya.agent import Agent
en.use('ru')
SAFE = {}


def load(self):
    return json.loads(json.dumps(SAFE.get(self.F, {})))


def save(self, v):
    SAFE[self.F] = v
servers.Vault.load, servers.Vault.save = load, save


class Model(http.server.BaseHTTPRequestHandler):
    """поддельная модель: отвечает по сценарию и запоминает, что у неё просили"""
    plan, got = [], []

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.out(200, {'data': [{'id': 'b'}, {'id': 'a'}]})

    def out(self, code, j):
        b = json.dumps(j).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        Model.got.append((b, self.headers.get('Authorization'), self.path))
        x = Model.plan.pop(0) if Model.plan else 'хорошо'
        if isinstance(x, tuple):
            return self.out(*x)
        if x == 'молчит':
            time.sleep(3)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        D = [{'content': c} for c in x] if isinstance(x, str) else [
            {'tool_calls': [
                {'index': 0, 'id': f'id{i}', 'function': {'name': n, 'arguments': json.dumps(a)}}
            ]} for i, (n, a) in enumerate(x)
        ]
        for d in D:
            self.wfile.write(b'data: ' + json.dumps({'choices': [{'delta': d}]}).encode() + b'\n\n')
        self.wfile.write(b'data: [DONE]\n\n')


S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Model)
threading.Thread(target=S.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{S.server_port}/v1'


class Computer:
    """понарошечный компьютер: ничего не делает, только записывает"""
    SHELL, NAME = 'bash', 'Тестовая система'

    def __init__(self):
        self.did = []

    def __getattr__(self, n):
        if n in ('show', 'term', 'term_end', 'router', 'reload') or n.startswith('_'):
            raise AttributeError(n)

        def f(*a, **k):
            self.did.append((n, *a, *k.values()))
            return 'Готово'
        return f


class Case(unittest.TestCase):
    def setUp(self):
        Model.plan, Model.got = [], []
        SAFE.clear()
        self.ev, self.yes = [], False
        self.pc = Computer()

    def on(self, k, v):
        self.ev.append((k, v))
        return self.yes if k == 'confirm' else None

    def agent(self, connected=True, **cfg):
        a = Agent(cfg, self.pc, self.on)
        connected and a.api.setup(URL, 'проверка')
        return a

    def kinds(self):
        return [k for k, _ in self.ev]


class Address(unittest.TestCase):
    def test_what_people_paste(self):
        for a, b in {
            '127.0.0.1:11434': 'http://127.0.0.1:11434/v1', 'http://localhost:8080/': 'http://localhost:8080/v1',
            'api.example.com': 'https://api.example.com/v1',
            'https://api.example.com/v1/chat/completions': 'https://api.example.com/v1',
            'https://example.com/api/openai/': 'https://example.com/api/openai'
        }.items():
            self.assertEqual(api.clean_url(a), b)
        for bad in ('ftp://example.com', 'http://', 'https://user:pass@example.com/v1', ''):
            with self.assertRaises(ValueError, msg=bad):
                api.clean_url(bad)


class Talk(Case):
    def test_answer_and_thoughts(self):
        Model.plan = ['<think>хм</think>Привет, я тут']
        a = self.agent()
        a.say('расскажи о себе подробно')
        self.assertEqual(self.ev[-1], ('done', 'Привет, я тут'))
        self.assertFalse([v for k, v in self.ev if k == 'text' and 'хм' in v])
        self.assertEqual(Model.got[0][0]['model'], 'проверка')
        self.assertTrue(Model.got[0][2].endswith('/v1/chat/completions'))

    def test_two_tools_with_the_same_index(self):
        Model.plan = [[('open_app', {'name': 'one'}), ('open_app', {'name': 'two'})], 'Открыла обе']
        self.agent().say('открой, пожалуйста, программы one и two')
        self.assertEqual([d[1] for d in self.pc.did if d[0] == 'open_app'], ['one', 'two'])
        self.assertIn('done', self.kinds())

    def test_server_without_optional_parameters(self):
        Model.plan = [
            (400, {'error': {'message': "Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens' instead."}}),
            (400, {'error': {'message': "'temperature' does not support 0.25 with this model"}}), 'получилось'
        ]
        self.agent().say('расскажи что-нибудь длинное')
        self.assertEqual(self.ev[-1], ('done', 'получилось'))
        self.assertIn('max_completion_tokens', Model.got[-1][0])
        self.assertNotIn('temperature', Model.got[-1][0])

    def test_errors_are_human(self):
        for code, word in ((401, 'ключ'), (404, 'нет такой модели'), (429, 'лимит'), (500, '500')):
            Model.plan = [(code, {'error': {'message': 'x'}})]
            self.agent().say('расскажи что-нибудь длинное')
            self.assertEqual(self.ev[-1][0], 'error')
            self.assertIn(word, self.ev[-1][1])

    def test_model_is_off(self):
        a = self.agent()
        a.cfg['url'] = 'http://127.0.0.1:1/v1'
        a.say('расскажи что-нибудь длинное')
        self.assertEqual(self.ev[-1][0], 'error')
        self.assertIn('достучаться', self.ev[-1][1])
        self.assertEqual(a.hist, [])

    def test_stop_while_silent(self):
        Model.plan = ['молчит']
        a = self.agent()
        threading.Timer(.4, a.stop.set).start()
        t = time.monotonic()
        a.say('расскажи что-нибудь длинное')
        self.assertLess(time.monotonic() - t, 2)
        self.assertEqual(self.ev[-1][0], 'stopped')


class NoModel(Case):
    def test_says_where_to_connect(self):
        self.agent(False).say('составь мне план на неделю')
        self.assertEqual(self.ev[-1][0], 'nomodel')
        self.assertIn('Подключить модель', self.ev[-1][1])
        self.assertEqual(Model.got, [])

    def test_simple_things_still_work(self):
        a = self.agent(False)
        a.say('громкость 30')
        self.assertIn(('volume', 'set', 30), self.pc.did)
        a.say('привет')
        self.assertEqual(self.ev[-1][0], 'done')
        self.assertEqual(Model.got, [])


class Key(Case):
    def test_only_in_the_vault(self):
        a = self.agent()
        a.api.setup(URL, 'm', 'secret-for-test')
        with open(os.path.join(common.CONF, 'config.json'), encoding='utf-8') as f:
            self.assertNotIn('secret-for-test', f.read())
        a.say('расскажи что-нибудь длинное')
        self.assertEqual(Model.got[-1][1], 'Bearer secret-for-test')

    def test_not_sent_to_another_address(self):
        a = self.agent()
        a.api.setup(URL, 'm', 'secret-for-test')
        self.assertEqual(a.api.key('https://example.com/v1'), '')
        a.api.setup('https://example.com/v1', 'm')
        self.assertEqual(SAFE['model.bin'], {})

    def test_forget(self):
        a = self.agent()
        a.api.setup(URL, 'm', 'secret-for-test')
        a.api.forget()
        self.assertFalse(a.api.ready())
        self.assertEqual(SAFE['model.bin'], {})


class Safety(Case):
    def ask(self, tool, args, text='сделай это командой в терминале'):
        Model.plan = [[(tool, args)], 'ясно']
        a = self.agent()
        a.say(text)
        return a

    def test_dangerous_command_waits_for_yes(self):
        self.ask('run_command', {'command': 'rm -rf ~/Documents'})
        self.assertIn('confirm', self.kinds())
        self.assertFalse([d for d in self.pc.did if d[0] == 'run_command'])
        self.yes = True
        self.ask('run_command', {'command': 'rm -rf ~/Documents'})
        self.assertTrue([d for d in self.pc.did if d[0] == 'run_command'])

    def test_power_and_process(self):
        self.ask('power', {'action': 'shutdown'}, 'выключи компьютер, пора спать')
        self.ask('kill_process', {'pid': 1}, 'заверши зависшую программу')
        self.assertEqual(self.kinds().count('confirm'), 2)
        self.assertFalse([d for d in self.pc.did if d[0] in ('power', 'kill_process')])

    def test_after_reading_a_page_nothing_goes_unasked(self):
        Model.plan = [[('read_page', {'url': 'https://example.com'})], [('trash', {'paths': ['/tmp/x']})], 'ясно']
        self.agent().say('прочитай страницу и скажи, о чём она')
        self.assertIn('confirm', self.kinds())
        self.assertFalse([d for d in self.pc.did if d[0] == 'trash'])

    def test_router_is_not_the_computer(self):
        self.ask('power', {'action': 'reboot'}, 'перезагрузи роутер в прихожей, он опять завис')
        self.assertFalse([d for d in self.pc.did if d[0] == 'power'])

    def test_passwords_stay_out_of_memory(self):
        self.ask('remember', {'fact': 'пароль от почты 123'}, 'запомни пароль от почты 123')
        self.assertNotIn('123', json.dumps(common.memory(), ensure_ascii=False))


class Quick(unittest.TestCase):
    def test_words(self):
        for t, want in {
            'Открой ютуб': ('open_app', {'name': 'ютуб'}), 'сделай потише': ('volume', {'action': 'down'}),
            'mute': ('volume', {'action': 'mute'}), 'пауза': ('media', {'action': 'play_pause'}),
            'напомни через 10 минут попить': ('timer', {'minutes': 10.0, 'text': 'попить'})
        }.items():
            self.assertEqual(lite.quick(t), want, t)
        self.assertEqual(lite.power('перезагрузи роутер'), 'нет')

    def test_reminder_is_only_a_reminder(self):
        self.assertEqual(lite.quick('напомни через 5 минут сделать звук тише')[0], 'timer')
        self.assertEqual(lite.quick('remind me in 5 minutes to turn the volume down')[0], 'timer')
        # просьб две: решает модель, а не догадка
        self.assertIsNone(lite.quick('напомни через 40 минут вынуть пирог и заодно сделай звук тише'))


if __name__ == '__main__':
    unittest.main()
