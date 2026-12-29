"""Окно «Подключить модель»: адрес, ключ и название. Ключ отсюда уходит прямо в хранилище системы, в переписку не попадает."""
import threading, urllib.parse
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from .api import ApiError, clean_url, is_local
from .en import tr
PLACES = [
    ('Ollama на этом компьютере', 'http://127.0.0.1:11434/v1'),
    ('llama.cpp на этом компьютере', 'http://127.0.0.1:8080/v1'),
    ('OpenAI', 'https://api.openai.com/v1'),
    ('Другой адрес', '')
]


class Setup(QWidget):
    told = Signal(object)

    def __init__(self, fox):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.fox, self.api = fox, fox.agent.api
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(tr('Лися: модель'))
        s = fox.bubble.px
        r = s // 2
        self.setMinimumWidth(s * 34)
        self.setStyleSheet(
            f'''QWidget {{ background: #000; color: #f6f3ef; font-size: {s}px }}
            QLineEdit, QComboBox {{ border: 1px solid #444; border-radius: {r}px; padding: {r}px {s}px }}
            QLineEdit:focus, QComboBox:focus {{ border-color: #ff9d4d }}
            QLineEdit {{ selection-background-color: #ff9d4d }}
            QComboBox QLineEdit {{ border: 0; padding: 0 }}
            QComboBox QAbstractItemView {{ border: 1px solid #444; selection-background-color: #ff9d4d; selection-color: #000 }}
            QPushButton {{ background: #1c1c1f; color: #eee; border: 0; border-radius: {r}px; padding: {s * 2 // 3}px {s}px }}
            QPushButton#main {{ background: #ff9d4d; color: #000 }}
            QPushButton:disabled {{ color: #777 }}
            QLabel#hint {{ color: #a9a5a0 }}'''
        )
        l = QVBoxLayout(self)
        l.setContentsMargins(s * 2, s * 2, s * 2, s * 2)
        l.setSpacing(round(s * .7))
        head = QLabel(tr('Чем мне думать? Подойдёт любой сервер с OpenAI API, и облачный, и свой'))
        head.setWordWrap(True)
        l.addWidget(head)
        self.place = QComboBox()
        for t, u in PLACES:
            self.place.addItem(tr(t), u)
        l.addWidget(self.place)
        self.url = self._line(l, 'Адрес', 'http://127.0.0.1:11434/v1')
        self.key = self._line(l, 'Ключ', '')
        self.key.setEchoMode(QLineEdit.Password)
        l.addWidget(QLabel(tr('Название модели')))
        row = QHBoxLayout()
        self.model = QComboBox()
        self.model.setEditable(True)
        self.model.setInsertPolicy(QComboBox.NoInsert)
        row.addWidget(self.model, 1)
        self.look = QPushButton(tr('Показать список'))
        self.look.clicked.connect(self.ask_models)
        row.addWidget(self.look)
        l.addLayout(row)
        self.note = QLabel()
        self.note.setObjectName('hint')
        self.note.setWordWrap(True)
        self.note.setMinimumHeight(s * 4)
        l.addWidget(self.note)
        row = QHBoxLayout()
        self.off = QPushButton(tr('Отключить'))
        self.off.clicked.connect(self.disconnect_)
        self.off.setVisible(self.api.ready())
        row.addWidget(self.off)
        row.addStretch(1)
        self.save = QPushButton(tr('Проверить и сохранить'))
        self.save.setObjectName('main')
        self.save.clicked.connect(self.go)
        row.addWidget(self.save)
        l.addLayout(row)
        self.url.setText(self.api.cfg.get('url') or PLACES[0][1])
        self.model.setEditText(self.api.cfg.get('model', ''))
        self.url.textChanged.connect(self.about_key)
        self.place.setCurrentIndex(next((i for i, p in enumerate(PLACES) if p[1] == self.url.text()), len(PLACES) - 1))
        self.place.activated.connect(self.pick)
        self.told.connect(self.answer)
        self.about_key()
        self.say('Ключ нужен облачным серверам. Своему, без пароля, оставь поле пустым')

    def _line(self, l, name, hint):
        l.addWidget(QLabel(tr(name)))
        e = QLineEdit()
        e.setPlaceholderText(hint)
        l.addWidget(e)
        return e

    def pick(self, i):
        self.url.setText(PLACES[i][1])
        self.model.clear()
        self.url.setFocus()

    def about_key(self):
        """старый ключ не показываем, только говорим, что он есть"""
        try:
            has = bool(self.api.key(clean_url(self.url.text())))
        except ValueError:
            has = False
        self.key.setPlaceholderText(tr('сохранён, можно не вводить') if has else '')

    def say(self, t, bad=False):
        self.note.setText(tr(t))
        self.note.setStyleSheet('color: #ff9d4d' if bad else '')

    def typed(self):
        """None: поле пустое, значит остаётся сохранённый ключ"""
        return self.key.text().strip() or None

    def work(self, f):
        """сеть в отдельном потоке, чтобы окно не застывало"""
        for b in (self.save, self.look, self.off):
            b.setEnabled(False)

        def run():
            try:
                r = f()
            except (ApiError, ValueError) as e:
                r = ('bad', str(e))
            except TimeoutError:
                r = ('bad', 'Сервер отвечает слишком долго')
            except OSError:
                r = ('bad', 'По этому адресу никто не отвечает. Проверь адрес и запущен ли сервер')
            except Exception as e:
                r = ('bad', type(e).__name__)
            try:
                self.told.emit(r)
            except RuntimeError:  # окно уже закрыли
                pass
        threading.Thread(target=run, daemon=True).start()

    def ask_models(self):
        u, k = self.url.text(), self.typed()
        self.say('Спрашиваю сервер')
        self.work(lambda: ('models', self.api.models(u, k)))

    def go(self):
        u, k, m = self.url.text(), self.typed(), self.model.currentText().strip()
        if not m:
            return self.say('Напиши название модели или нажми «Показать список»', True)
        self.say('Проверяю. Большая модель на своём компьютере первый раз загружается до пары минут')

        def do():
            self.api.check(u, m, k)
            return 'ok', self.api.setup(u, m, k)  # хранилище может спросить свой пароль, поэтому тоже не в главном потоке
        self.work(do)

    def answer(self, r):
        for b in (self.save, self.look, self.off):
            b.setEnabled(True)
        kind, v = r
        if kind == 'bad':
            self.say(v, True)
        elif kind == 'models':
            now = self.model.currentText()
            self.model.clear()
            self.model.addItems(v)
            self.model.setEditText(now if now in v or not v else v[0])
            self.say(f'Нашла моделей: {len(v)}' if v else 'Сервер отвечает, но список пуст. Впиши название вручную', not v)
            v and self.model.showPopup()
        else:
            w, h = v, urllib.parse.urlsplit(self.api.cfg['url'])
            if not w and h.scheme == 'http' and not is_local(h.hostname):
                w = 'Адрес без https: ключ и разговор идут по сети открытым текстом'
            self.close()
            self.fox.connected(w)

    def disconnect_(self):
        self.api.forget()
        self.close()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.close()
        super().keyPressEvent(e)
