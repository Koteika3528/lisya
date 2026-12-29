"""Тело Лиси: прозрачное окно, походка, облачко речи и строка для просьбы."""
import json, os, random, re, sys, threading, time
from collections import OrderedDict
from PySide6.QtCore import QMimeDatabase, QEvent, QObject, QPoint, QPointF, QRect, QRectF, Qt, QTimer, Signal, QElapsedTimer
from PySide6.QtGui import QAction, QActionGroup, QBitmap, QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap, QRegion, QTransform
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QSystemTrayIcon, QVBoxLayout, QWidget
import math
from . import common
from .agent import Agent
from . import lite, scenes, card, __version__
from .sense import Sense
from .en import tr, en
from . import en as lang
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sprites')
LINUX = sys.platform.startswith('linux')
FONT = 'Inter' if LINUX else 'Segoe UI'
if not LINUX and sys.platform == 'win32':
    from . import wapi
else:
    wapi = None
AUTO = os.path.expanduser('~/.config/autostart/lisya-open.desktop')
RUN = r'Software\Microsoft\Windows\CurrentVersion\Run'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVER = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus | (
    Qt.X11BypassWindowManagerHint if LINUX else Qt.Tool
)


class Clips:
    """кадры грузятся по мере надобности, последние остаются в памяти"""

    def __init__(s):
        s.m = json.load(open(os.path.join(D, 'clips.json')))
        s.c = OrderedDict()
        s.k = 1.0

    def scale(s, k):
        s.k = k
        s.c.clear()

    def get(s, n, i, flip):
        q = (n, i, flip)
        if q in s.c:
            s.c.move_to_end(q)
            return s.c[q]
        im = QImage(os.path.join(D, n, f'{i:03d}.webp')).convertToFormat(QImage.Format_ARGB32_Premultiplied)
        b = s.m['clips'][n.removesuffix('_h').removesuffix('_w').removesuffix('_l')]['box']
        im = im.copy(QRect(b[0], b[1], b[2] - b[0], b[3] - b[1]))
        if flip:
            im = im.mirrored(True, False)
        im = im.scaled(
            max(1, round(im.width() * s.k)), max(1, round(im.height() * s.k)), Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation
        )
        s.c[q] = im
        while len(s.c) > 520:
            s.c.popitem(False)
        return im


class Bridge(QObject):
    ev = Signal(str, object)


class Fox(QWidget):
    def __init__(self, app, osapi, cfg):
        super().__init__(None, OVER)
        self.app, self.cfg, self.os = app, cfg, osapi
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle('Лися')
        self.setCursor(Qt.PointingHandCursor)
        self.clips = Clips()
        self.clip, self.t0, self.flip = 'idle', time.monotonic(), False
        self.sx = self.sy = 1.0
        self.pop = -9.0
        self.vx = self.vy = 0.0
        self.state = 'free'
        self.until = time.monotonic() + 2
        self.goal = None
        self.touch = time.monotonic()
        self.press = None
        self.queue = []
        self.sc = None
        self.sct = 0.0
        self.hold = self.perch = self.jmp = None
        self.seen = []
        self.last_sc = time.monotonic()
        self.side = 1
        self.side_t = 0.0
        self.film = False
        self.gone = False
        self.away_game = False
        self.mt = 0.0
        self.mode = 'free'
        self.over = 0.0
        self.scanning = self.peeked = False
        self.hole = None
        self.wl = None
        self.shake = 0.0
        self.moved = 0.0
        self.edge = 0.0
        self.pil = Pillow()
        self.item = Item()
        self.warned = 0.0
        self.stay = bool(cfg.get('stay'))
        self.napping = False
        self.calls = []
        self.shape = None
        self.tossed = None
        self.swings = 0
        self.lx = 0
        self.dx_ = 0
        self.doing = 0
        self.do1 = None
        self.br = Bridge()
        self.br.ev.connect(self.event_)
        self.agent = Agent(cfg, osapi, self.emit)
        self.sense = Sense(osapi) if hasattr(osapi, 'sense') else None
        self.busy = self.back = False
        self.pend = None
        self.timers = []
        self.waiting = None
        self.bubble = Bubble(self)
        self.ask = Ask(self)
        self.size_()
        a = self.area()
        self.x_, self.y_ = float(a.right() + 60 * self.k), float(self.floor())
        self.walk_to(a.right() - a.width() * .22)
        self.tick_ = QTimer(self, timeout=self.tick, timerType=Qt.PreciseTimer)
        self.tick_.start(33)
        self.last = time.monotonic()
        self.menu_()
        self.tray()
        self.show()
        if LINUX and app.platformName() == 'xcb':
            from .xshape import Shape
            self.shape = Shape()
        self.after(3500, self.hello)
        threading.Thread(target=self.agent.warm, daemon=True).start()

        threading.Thread(target=card.describe, args=(osapi.NAME,), daemon=True).start()

    def after(self, ms, f):
        """вместо QTimer.singleShot: тот держит слабую ссылку, и если она умирает в потоке мозгов, программа падает"""
        self.calls.append((time.monotonic() + ms / 1000, f))
    # --- размеры и место

    def screen_(self):
        s = QGuiApplication.screenAt(QPoint(int(getattr(self, 'x_', 0)), int(getattr(self, 'y_', 0)) - 40))
        return s or QGuiApplication.primaryScreen()

    def area(self):
        g = self.screen_().availableGeometry()
        if getattr(self, 'cut_', 0) > g.center().x():
            g.setRight(int(self.cut_))
        return g

    def ground(self):
        return self.area().bottom() + 1

    def floor(self):
        return self.hold if self.hold is not None else self.ground()

    def metrics(self):
        s = QGuiApplication.primaryScreen()
        return (s.geometry().height(), self.devicePixelRatio(), s.devicePixelRatio())

    def size_(self):
        self._m = self.metrics()
        h = QGuiApplication.primaryScreen().geometry().height() * {
            's': .11, 'm': .155, 'l': .21, 'xl': .30
        }[self.cfg.get('size', 'm')] * (.72 if self.film else 1)
        self.k = h / self.clips.m['height']
        self.clips.scale(self.k * self.devicePixelRatio())

    def frame_(self):
        c = self.clips.m['clips'][self.clip]
        i = int((time.monotonic() - self.t0) * c['fps'])
        return (i % c['n'] if c['loop'] else min(i, c['n'] - 1)), i >= c['n'], c

    def start(self, name, dur=None):
        """сценка из scenes.py"""
        s = scenes.S[name]
        if self.sc == name:
            return
        self.play(s['clip'], pop=True)
        self.flip = False
        self.t0 = self.sct = time.monotonic()
        self.sc = name
        self.until = self.sct + (dur or s['dur'])
        if 'any' in s['tags']:
            self.last_sc = self.until
            self.seen = (self.seen + [name])[-9:]

    def play(self, n, flip=None, pop=False):
        self.sc = None
        if n == self.clip and (flip is None or flip == self.flip):
            return
        big = {'lie', 'flop', 'getup', 'crouch', 'sit', 'sit2', 'type', 'sleep', 'sleepy', 'sithappy', 'think'}
        ch = (n in big) != (self.clip in big) or n in ('sleep', 'think') or pop
        self.clip, self.t0 = n, time.monotonic()
        self.flip = self.flip if flip is None else flip
        if ch:
            self.pop = time.monotonic()
        if n not in ('walk', 'run', 'side', 'crouch', 'drag'):
            self.flip = False

    def place(self):
        if self.sc:
            return self.place_scene()
        i, _, c = self.frame_()
        b, f = c['box'], self.clips.m['foot']
        m = 14
        w, h = (b[2] - b[0]) * self.k, (b[3] - b[1]) * self.k
        ax = (f[0] - b[0]) * self.k
        ax = w - ax if self.flip else ax
        ay = (f[1] - b[1]) * self.k
        self.anchor = (ax + m, ay + m)
        g = QRect(round(self.x_ - ax - m), round(self.y_ - ay - m), round(w) + 2 * m, round(h) + 2 * m)
        if g != self.geometry():
            self.setGeometry(g)
        self.im = self.clips.get(self.clip, i, self.flip)
        key = (self.clip, i // 2, self.flip, round(self.sy, 2), self.k)
        if key != getattr(self, '_mk', None):
            self._mk = key
            q = QImage(g.size(), QImage.Format_ARGB32_Premultiplied)
            q.fill(0)
            p = QPainter(q)
            self.draw(p, w, h, m)
            p.end()
            self.cut(q, g)

    def cut(self, q, g):
            if wapi:  # Windows сама пропускает мышь сквозь прозрачное; на время нажатия пропускает и сквозь неё
                wapi.through(int(self.winId()), bool(self.hole and time.monotonic() < self.hole[2]))
                return
            if self.hole and time.monotonic() < self.hole[2]:  # место, куда она нажимает, для мыши всегда открыто
                p = QPainter(q)
                p.setCompositionMode(QPainter.CompositionMode_Clear)
                p.fillRect(
                    QRect(round(self.hole[0] - g.left()) - 13, round(self.hole[1] - g.top()) - 13, 26, 26),
                    Qt.transparent
                )
                p.end()
            a = q.scaled(
                max(1, q.width() // 4), max(1, q.height() // 4), Qt.IgnoreAspectRatio, Qt.SmoothTransformation
            )
            z = QImage(a.size(), QImage.Format_ARGB32_Premultiplied)
            z.fill(0)
            p = QPainter(z)
            for ox, oy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                for _ in range(3):
                    p.drawImage(ox, oy, a)
            p.end()
            m = z.createAlphaMask(Qt.ThresholdDither)
            if self.shape and self.shape.ok:
                d = self.devicePixelRatio()
                fx, fy = g.width() / z.width() * d, g.height() / z.height() * d
                self.shape.set(
                    self.winId(),
                    [
                        (
                            b.x() * fx, b.y() * fy, b.width() * fx + 1, b.height() * fy + 1
                        ) for b in QRegion(QBitmap.fromImage(m))
                    ]
                )
            else:
                self.setMask(QBitmap.fromImage(m.scaled(g.size())))

    def place_scene(self):
        s = scenes.S[self.sc]
        if s['seq']:  # в длинной сценке клипы сменяют друг друга
            t = time.monotonic() - self.sct
            q = [z for z in s['seq'] if z[0] <= t][-1]
            b0 = q[2] if len(q) > 2 else q[0]
            self.clip = q[1]
            self.t0 = max(self.sct + b0, 0)
        i, _, c = self.frame_()
        i = max(0, i)
        k = self.k
        f = self.clips.m['foot']
        W, H = self.clips.m['size']
        l, t, r, b = s['pad']
        self.anchor = ((l + f[0]) * k, (t + f[1]) * k)
        g = QRect(
            round(self.x_ - self.anchor[0]), round(self.y_ - self.anchor[1]), round((l + W + r) * k),
            round((t + H + b) * k)
        )
        if g != self.geometry():
            self.setGeometry(g)
        self.im = self.clips.get(self.clip, i, False)
        self.box = c['box']
        key = (self.sc, int((time.monotonic() - self.sct) * 12), k)
        if key != getattr(self, '_mk', None):
            self._mk = key
            q = QImage(g.size(), QImage.Format_ARGB32_Premultiplied)
            q.fill(0)
            p = QPainter(q)
            self.draw_scene(p)
            p.end()
            self.cut(q, g)

    def draw_scene(self, p):
        s = scenes.S[self.sc]
        t = time.monotonic() - self.sct
        k = self.k
        f = self.clips.m['foot']
        b = self.box
        fn = s['f']
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.translate(*self.anchor)
        p.scale(k, k)
        dx, dy, ro, sx, sy = s['pose'](t) if s['pose'] else (0, 0, 0, 1, 1)
        fn(p, t, 'wb')
        p.save()
        p.scale(self.sx, self.sy)
        p.translate(dx, dy - 200)
        p.rotate(ro)
        p.scale(sx, sy)
        p.translate(0, 200)
        hd = self.clip.startswith('na')
        scenes.begin(fn)
        fn(p, t, 'bb')
        q = QRectF(b[0] - f[0], b[1] - f[1], b[2] - b[0], b[3] - b[1])
        i = max(0, self.frame_()[0])
        scenes.OVER[0] = hd
        hp = (dx, dy, ro)
        g = lambda z: self.clips.get(self.clip + z, i, False)
        # белая кайма прядей
        if hd:
            scenes.locks(p, fn, t, q, g('_w'), hp)
        p.drawImage(q, self.im)
        # прядь за спиной, рука, прядь на груди, голова
        if hd:
            scenes.locks(p, fn, t, q, g('_l'), hp, True)
            fn(p, t, 'bm')
            scenes.locks(p, fn, t, q, g('_l'), hp, False)
            p.drawImage(q, g('_h'))
        fn(p, t, 'bf')
        p.restore()
        fn(p, t, 'wf')

    def draw(self, p, w, h, m):
        ax, ay = self.anchor
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.translate(ax, ay)
        p.scale(self.sx, self.sy)
        p.translate(-ax, -ay)
        p.drawImage(QRectF(m, m, w, h), self.im)

    def paintEvent(self, e):
        if self.sc and hasattr(self, 'box'):
            p = QPainter(self)
            self.draw_scene(p)
            p.end()
            return
        if hasattr(self, 'im'):
            p = QPainter(self)
            _, _, c = self.frame_()
            b = c['box']
            self.draw(p, (b[2] - b[0]) * self.k, (b[3] - b[1]) * self.k, 14)
    # --- жизнь

    def tick(self):
        n = time.monotonic()
        for c in [c for c in self.calls if c[0] <= n]:
            self.calls.remove(c)
            c[1]()
        dt = min(n - self.last, .1)
        self.last = n
        u = n - self.pop
        import math
        w = math.exp(-u / .12) * math.cos(u * 22) if u < 1 else 0
        self.sy, self.sx = 1 - .15 * w, 1 + .09 * w
        if self.menu.isVisible() and self.state == 'free':
            self.goal = None
            self.until = max(self.until, n + .5)
        if self.state == 'drag':
            v = QCursor.pos().x() - self.lx
            self.lx = QCursor.pos().x()
            # трясут: считаем рывки туда-сюда
            if abs(v) > 14 and v * self.dx_ < 0:
                self.swings += 1
                self.tsw = n
            if abs(v) > 14:
                self.dx_ = v
            if self.swings and n - getattr(self, 'tsw', n) > 2.5:
                self.swings = 0
        if self.state == 'drag':
            c = QCursor.pos()
            self.x_ += (c.x() - self.x_) * .5
            self.y_ += (c.y() + 330 * self.k - self.y_) * .5
        elif self.state == 'fall':
            self.vy += (3000 if self.tossed is not None else 4200) * dt
            y0 = self.y_
            self.y_ += self.vy * dt
            w = self.wrect()
            if w and not self.pil.isVisible() and y0 <= w.top() <= self.y_ and w.left() + 20 < self.x_ < w.right() - 20 and w.top() - self.area().top() > 330 * self.k:
                h, self.tossed = self.tossed, None
                self.sit_on(w)
                h and h > 260 * self.k and (
                    self.start('splat'), setattr(self, 'until', n + 1.65),
                    setattr(self, 'queue', [('dustoff', 1.9), ('scold', 3), ('sit', 8)])
                )
            if self.state != 'fall':
                pass
            elif self.pil.isVisible():
                self.x_ += (self.pil.cx - self.x_) * min(1, dt * 6)
            if self.state != 'fall':
                pass
            elif self.pil.isVisible() and self.y_ >= self.ground() - 150 * self.k:
                self.y_ = self.ground()
                self.state = 'free'
                self.pil.hide()
                self.x_ = self.pil.cx
                self.start('onpillow')
                self.queue = [('crouch', .5), ('happy', 2.2)]
            elif self.y_ >= self.floor() and self.tossed is not None:
                self.y_ = self.floor()
                h, self.tossed = self.tossed, None
                self.crash(h)
            elif self.y_ >= self.floor():
                self.y_ = self.floor()
                self.state = 'free'
                self.pop = n
                self.play('wow', pop=True)
                self.until = n + 1.4
                self.queue = []
        elif self.state == 'scale':  # карабкается по окну вверх, перехватывая лапками
            w = self.wrect()
            paw = self.clips.m['paw'] * self.k
            if not w or not w.left() < w.left() + self.wx < w.right():
                self.state = 'fall'
                self.vy = 0
                self.tossed = max(0., self.ground() - self.y_)
                self.play('drag')
            else:
                self.x_ = w.left() + self.wx + 3 * self.k * math.sin(n * 9)
                d = 620 * self.k * dt * (.35 + abs(math.sin(n * 7)))
                T = w.top() + paw
                if self.y_ > T:
                    self.y_ = max(T, self.y_ - d)
                else:
                    self.y_ = T
                if abs(self.y_ - T) < 2:
                    self.hold = float(w.top())
                    self.perch = (self.sense.win['id'], self.wx)
                    self.wl = None
                    self.shake = 0
                    self.moved = n - 1
                    self.state = 'climb'
                    self.play('climb')
        elif self.state == 'jump':
            x0, y0, x1, y1, t0, d, cb = self.jmp
            v = min(1, (n - t0) / d)
            self.x_ = x0 + (x1 - x0) * v
            self.y_ = y0 + (y1 - y0) * v - 4 * v * (1 - v) * (
                70 * self.k + abs(x1 - x0) * .16 + max(0, y0 - y1) * .12
            )
            if v >= 1:
                self.state = 'free'
                self.pop = n
                self.hold = y1 if abs(y1 - self.ground()) > 6 else None
                self.jmp = None
                self.play('idle')
                self.until = n + .4
                cb and cb()
        elif self.state in ('cling', 'climb') and self.perch:
            pass
        elif self.state == 'haul':  # тянет ползунок или несёт файл: всё время рядом с указателем
            xs, ys, X0, Y0, X1, Y1, t0, d, ox, oy, kind = self.jmp
            v = max(0, min(1, (n - t0) / d))
            e = v * v * (3 - 2 * v)
            X, Y = X0 + (X1 - X0) * e, Y0 + (Y1 - Y0) * e
            m = min(1, max(0, (n - t0 + .2) / .3))
            self.x_ = xs + (X + ox - xs) * m
            self.y_ = ys + (Y + oy - ys) * m - (
                abs(math.sin((n - t0) * 11)) * 16 * self.k if kind == 'carry' and 0 < v < 1 else 0
            )
            self.hole = (X, Y, n + .7)
            self._mk = None
            kind == 'carry' and self.item.at(
                X, Y - (abs(math.sin((n - t0) * 11)) * 16 * self.k if 0 < v < 1 else 0), max(0, n - t0 - d) / .35
            )
            if v >= 1 and (kind == 'slide' or n > t0 + d + .45):
                self.state = 'free'
                self.jmp = None
                self.hold = self.y_ if abs(self.y_ - self.ground()) > 6 else None
                self.scanning = kind == 'slide'
                self.peeked = False
                self.until = n + 1
                if kind == 'carry':
                    self.item.hide()
                    self.play('happy', pop=True)
                # корзина под самым верхом: спрыгивает, чтобы голова не пряталась
                if kind == 'carry' and self.y_ - 345 * self.k < self.area().top():
                    self.jump(
                        min(self.area().right() - 60 * self.k, self.x_ + 90 * self.k),
                        self.area().top() + 360 * self.k, lambda: self.play('happy')
                    )
        elif self.state == 'slide':
            i, end, c = self.frame_()
            self.y_ = self.edge + (c['dy'][i] * self.k if 'dy' in c else 0)
            if end and 'dy' in c:
                self.state = 'dangle'
                self.play('cling')
                self.until = n + .7
        elif self.state == 'dangle':
            self.y_ = self.edge + self.clips.m['paw'] * self.k
            if n > self.until or self.y_ > self.ground():
                self.state = 'fall'
                self.vy = 0
                self.play('drag')
        elif self.goal is not None:
            run = self.clip == 'run'
            v = (610 if run else 290) * self.k
            d = self.goal - self.x_
            if abs(d) <= v * dt:
                self.x_ = self.goal
                self.goal = None
                self.play('turn')
                self.until = n + .13
                self.queue.insert(0, ('idle', 1.2))
            else:
                self.x_ += v * dt * (1 if d > 0 else -1)
                self.y_ = self.floor()
        elif n >= self.until and self.busy and self.scanning and self.waiting is None:
            self.scan()
        elif n >= self.until and not self.busy and self.waiting is None:
            self.next()
        if n > self.mt:
            self.mt = n + .4
            self._m != self.metrics() and self.rescale()
            self.look()
        if self.sense:
            self.sense.fast = bool(self.perch)
        if self.perch and self.state in ('free', 'cling', 'climb'):
            self.ride()
        if self.state == 'free' and self.goal is None:
            self.y_ = self.floor()
        for t in [t for t in self.timers if t[0] <= n]:
            self.timers.remove(t)
            self.wake()
            self.play('wave', pop=True)
            self.until = n + 3
            self.bubble.say('Напоминаю: ' + t[1], 30)
            self.app.beep()
        if self.busy and self.waiting is None and self.bubble.wait and not self.bubble.text and n - self.touch > 14:
            self.bubble.dots('Думаю, ещё чуть-чуть')
        if n > getattr(self, 'nl', 0):
            self.nl = n + 15
            self.later()
        self.place()
        self.update()
        self.bubble.follow()
        self.ask.follow()
        self.ask.away()

    def later(self):
        if self.busy or self.waiting or self.ask.isVisible():
            return
        L = common.load('later.json', [])
        t = next((x for x in L if x['at'] <= time.time()), None)
        if not t:
            return
        if t['every']:
            t['at'] = time.time() + t['every'] * 60
        else:
            L.remove(t)
        common.save('later.json', L)
        self.back = True
        self.send(t['task'], True)
    # --- понимает, что происходит вокруг

    def wrect(self):
        """окно, с которым сейчас работают, если на его верхний край можно сесть"""
        s = self.sense
        w = s.win if s and s.ok else None
        if not w or w['full'] or w['max'] or s.media == 'video' and s.idle > 20:
            return None
        g = self.screen_().geometry()
        a = s.frac(w['f'][0], w['f'][1])
        b = s.frac(w['f'][0] + w['f'][2], w['f'][1] + w['f'][3])
        return QRect(
            QPoint(round(g.left() + a[0] * g.width()), round(g.top() + a[1] * g.height())),
            QPoint(round(g.left() + b[0] * g.width()), round(g.top() + b[1] * g.height()))
        )

    def sit_on(self, w):
        self.hold = float(w.top())
        self.y_ = self.hold
        self.perch = (self.sense.win['id'], self.x_ - w.left())
        self.wl = None
        self.shake = 0
        self.state = 'free'
        self.pop = time.monotonic()
        self.play('sit')
        self.until = time.monotonic() + random.uniform(15, 40)

    def ride(self):
        """едет вместе с окном. Дёрнули вниз или вбок: срывается, повисает на лапках и залезает обратно. Окно пропало: падает на подушку"""
        w = self.wrect()
        s = self.sense
        n = time.monotonic()
        paw = self.clips.m['paw'] * self.k
        if not w or s.win['id'] != self.perch[0] or w.top() - self.area().top() < 330 * self.k:
            self.perch = self.hold = self.wl = None
            self.goal = None
            self.state = 'fall'
            self.vy = -260 * self.k
            self.play('drag', pop=True)
            self.bubble.isVisible() and not self.busy and self.bubble.hide()
            if self.ground() - self.y_ > 260 * self.k:
                self.cushion(self.x_)
            return
        o = self.wl or (w.left(), w.top())
        d = (w.left() - o[0], w.top() - o[1])
        self.wl = (w.left(), w.top())
        self.shake = self.shake * .9 + max(abs(d[0]), d[1])
        self.moved = n if abs(d[0]) + abs(d[1]) > 1 else self.moved
        ease = .8 if self.state == 'free' else 1
        self.hold += (w.top() - self.hold) * ease
        if self.goal is None:
            self.x_ += (w.left() + min(self.perch[1], w.width() - 30) - self.x_) * ease
        else:
            self.perch = (self.perch[0], self.x_ - w.left())
        if self.state in ('free', 'climb') and self.shake > 46 * max(1, self.k * 2) and not self.busy or self.state == 'free' and self.shake > 150:
            self.state = 'cling'
            self.goal = None
            self.queue = []
            self.play('cling', pop=True)
            self.pop = n
        if self.state == 'cling':
            self.y_ = self.hold + paw
            if n - self.moved > .75:
                self.state = 'climb'
                self.play('climb')
        elif self.state == 'climb':
            i, end, c = self.frame_()
            self.y_ = self.hold + c['dy'][i] * self.k
            if end:
                self.state = 'free'
                self.shake = 0
                self.play('turn')
                self.until = n + .16
                self.queue = [(random.choice(('tired', 'happy')), 2.2), ('sit', random.uniform(6, 12))]

    def cushion(self, x):
        self.pil.up(
            max(self.area().left() + 200 * self.k, min(self.area().right() - 200 * self.k, x)), self.ground(), self.k
        )

    def jump(self, x, y, cb=None):
        d = ((x - self.x_) ** 2 + (y - self.y_) ** 2) ** .5
        self.goal = None
        self.perch = None
        self.state = 'jump'
        self.jmp = (self.x_, self.y_, x, y, time.monotonic(), max(.34, min(.85, .3 + d / 1900)), cb)
        self.play('run', flip=x > self.x_, pop=True)

    def descend(self):
        """слезает: ложится животом на край, спускает ноги, повисает на лапках и спрыгивает"""
        if self.hold is None:
            return
        if self.hold > self.ground():
            return self.jump(self.x_, float(self.ground()))
        self.perch = self.wl = None
        self.edge = self.hold
        self.hold = None
        self.goal = None
        self.state = 'slide'
        self.play('turn')
        self.after(130, lambda: self.state == 'slide' and self.play('slide'))

    def look(self):
        """раз в полсекунды: какой сейчас режим и не мешаю ли я"""
        s = self.sense
        n = time.monotonic()
        if not s:
            return
        m = self.mode = s.mode()
        film = m == 'movie' and bool(s.win and s.win['full'])
        if film != self.film:
            self.film = film
            self.size_()
            film and self.descend_now()
        hide = m == 'game' and not self.busy and self.waiting is None and not self.bubble.isVisible() and not self.ask.isVisible()
        if hide != self.away_game:
            self.away_game = hide
            self.setVisible(not hide and not self.gone)
        # мышь и клавиатура её не будят. Навели на неё: приоткроет глаза и снова уснёт, разбудит только щелчок
        if self.napping:
            u = self.underMouse()
            if u and not getattr(self, 'stir', False) and self.sc == 'zzz' and self.press is None:
                self.play('sleepy')
                self.until = n + 3
                self.queue = []
            self.stir = u
            self.over = self.close_t = 0
            return
        # указатель застыл у неё над головой или она стоит там, где работают: переходит в другой угол

        inside = self.underMouse() and not self.ask.isVisible() and self.press is None and not self.menu.isVisible()
        self.over = self.over + .4 if inside else 0
        near = False
        if s.ok and s.ptr and m in ('typing', 'work', 'movie') and self.hold is None:
            p = s.frac(*s.ptr)
            a = self.area()
            g = self.screen_().geometry()
            X = g.left() + p[0] * g.width()
            Y = g.top() + p[1] * g.height()
            near = abs(X - self.x_) < 260 * self.k and Y > self.y_ - 560 * self.k and s.idle < 3
        self.close_t = getattr(self, 'close_t', 0) + .4 if near and not inside else 0
        if (self.over > 6 or self.close_t > 4) and not self.busy and not self.stay and self.waiting is None and not self.bubble.isVisible() and not self.ask.isVisible() and n - self.touch > 45 and n - self.side_t > 90 and self.state == 'free' and self.goal is None:
            self.side_t = n
            self.side = -1 if self.x_ > self.area().center().x() else 1
            self.over = self.close_t = 0
            self.queue = []
            self.away_from = None
            if self.hold is None:
                self.walk_to(self.home())
            else:
                self.descend()

    def rescale(self):
        """сразу после входа система ещё не сообщила масштаб экрана, он приходит чуть позже: пересчитываем всё"""
        t = self.ask.e.text() if self.ask else ''
        b = self.bubble
        self.size_()
        self._mk = None
        b.px = b.size_px()
        b.f.setPixelSize(b.px)
        b.text and b.isVisible() and b.lay()
        v = self.ask.isVisible()
        self.ask.hide()
        self.ask.deleteLater()
        self.ask = Ask(self)
        self.ask.e.setText(t)
        v and self.ask.open()
        if self.hold is None and self.state == 'free':
            self.y_ = self.ground()
        self.x_ = max(self.area().left() + 60, min(self.area().right() - 60, self.x_))
        self.goal = None

    def wbox(self):
        """окно, с которым идёт работа, в точках Qt"""
        s = self.sense
        w = s.win if s and s.ok else None
        if not w:
            return None
        g = self.screen_().geometry()
        a = s.frac(w['f'][0], w['f'][1])
        b = s.frac(w['f'][0] + w['f'][2], w['f'][1] + w['f'][3])
        return QRect(
            QPoint(round(g.left() + a[0] * g.width()), round(g.top() + a[1] * g.height())),
            QPoint(round(g.left() + b[0] * g.width()), round(g.top() + b[1] * g.height()))
        )

    def scan(self):
        """пока нейросеть думает, ходит по верху окна и заглядывает внутрь; если стоит на кнопке, смотрит в сторону окна"""
        n = time.monotonic()
        w = self.wbox()
        if not w:
            self.scanning = False
            self.play('think')
            return
        c = w.center().x()
        if self.hold is not None and not self.perch and self.hold <= self.ground() and not self.peeked:
            self.peeked = True
            self.play('crouch', flip=self.x_ < c)
            self.until = n + random.uniform(1.4, 2.2)
            return
        self.peeked = True
        # думает на месте, а не бегает вокруг
        if not self.perch:
            self.play('think')
            self.until = n + 3
            return
        if w.top() - self.area().top() > 330 * self.k and self.wrect():
            if not self.perch:
                self.jump(
                    max(w.left() + 50, min(w.right() - 60, self.x_ + (c - self.x_) * .35)), float(w.top()),
                    lambda: self.wrect() and (
                        self.sit_on(self.wrect()), self.play('crouch', flip=self.x_ < c),
                        setattr(self, 'until', time.monotonic() + 1.3)
                    )
                )
                self.until = n + 1
                return
        elif self.hold is not None:
            self.jump(self.x_, float(self.ground()))
            self.until = n + .8
            return
        if self.clip in ('walk', 'idle', 'turn') or random.random() < .4:
            self.play('crouch', flip=self.x_ < c)
            self.until = n + random.uniform(1.3, 2.4)
        else:
            self.walk_to(max(w.left() + 50, min(w.right() - 60, c + random.uniform(-.42, .42) * w.width())))
            self.until = n + .2

    def descend_now(self):
        if self.hold is not None:
            self.hold = self.perch = None
            self.state = 'fall'
            self.vy = 0

    def home(self):
        a = self.area()
        return a.right() - 235 * self.k if self.side > 0 else a.left() + 185 * self.k

    def pick(self):
        import datetime
        d = datetime.date.today()
        ny = (d.month, d.day) >= (12, 18) or (d.month, d.day) <= (1, 14)
        win = d.month in (12, 1, 2)
        o = [
            k for k,
            v in scenes.S.items() if 'any' in v['tags'] and k not in self.seen and (ny or 'newyear' not in v['tags']) and (win or 'winter' not in v['tags'])
        ]
        return random.choice(o)

    def next(self):
        n = time.monotonic()
        s = self.sense
        m = self.mode
        idle = s.idle if s else n - self.touch
        if self.queue:
            c, d = self.queue.pop(0)
            self.act_(c, d)
            return
        if self.napping:
            self.start('zzz', 60)
            return
        if self.hold is not None and not self.perch:
            self.descend()
            return
        if min(idle, n - self.touch) > 60 * self.cfg.get('sleep_min', 1) and m not in ('movie', 'music'):
            if self.hold is not None:
                self.descend()
                return
            self.napping = True
            self.play('sit')
            self.until = n + 1.5
            self.queue = [('sleepy', 3.2)]
            return
        r = random.random()
        ps = self.cfg.get('pose')
        if ps and self.hold is not None and not self.perch:
            self.descend()
            return
        if ps == 'sit':
            self.play(random.choice(('sit', 'sit2', 'sit', 'sithappy')))
            self.until = n + random.uniform(8, 20)
            return
        if ps == 'lie' and not self.ask.isVisible():
            if self.clip == 'lie':
                self.until = n + 30
                return
            self.play('flop', pop=False)
            self.until = n + .87
            self.queue = [('lie', 30)]
            return
        if ps == 'stand':
            self.play(random.choice(('idle', 'idle2')))
            self.until = n + random.uniform(5, 10)
            return
        if self.ask.isVisible():
            self.play('idle2')
            self.until = n + 3
            return
        a = self.area()
        far = abs(self.x_ - self.home()) > a.width() * .1
        if s and n - self.warned > 420 and self.hold is None and (s.cpu > 85 or (s.bat or 99) < 15):
            self.warned = n
            self.start('fan' if s.cpu > 85 else 'lowbatt')
            return
        # пока хозяин занят, место в углу
        if m != 'free' and s and far and not self.stay and not self.perch and n - self.touch > 60 and n - getattr(self, 'went', 0) > 240:
            self.went = n
            self.walk_to(self.home())
            return
        if m == 'movie':
            if self.sc == 'popcorn' and r < .5:
                self.play(random.choice(('wow', 'happy', 'sithappy')), pop=True)
                self.until = n + 1.8
            else:
                self.start('popcorn', random.uniform(14, 40))
            return
        if m == 'music':
            self.start('lofi', random.uniform(20, 40))
            return
        if m == 'typing':
            self.play(random.choice(('type', 'sit', 'sit2')))
            self.until = n + random.uniform(5, 10)
            return
        w = self.wrect()
        if self.perch:
            if r < .25:
                self.descend()
            elif r < .5 and w:
                self.walk_to(max(w.left() + 60, min(w.right() - 60, self.x_ + random.uniform(-260, 260))))
            else:
                self.play(random.choice(('sit', 'sit2', 'idle', 'think', 'sithappy')))
                self.until = n + random.uniform(6, 16)
            return
        if n - getattr(self, 'lain', n - 60) > 75 and r < .22 and self.hold is None:
            self.lain = n
            self.play('flop', pop=False)
            self.until = n + .87
            self.queue = [('lie', random.uniform(14, 34)), ('getup', .7), ('idle', 1.5)]
            return
        if n - self.last_sc > (22 if m == 'free' else 55) and r < .7:
            self.start(self.pick())
            return
        if w and r > .9 and not self.stay and n - self.touch > 60 and w.width() > 500 * self.k and w.top() - a.top() > 330 * self.k:
            x = max(w.left() + 70, min(w.right() - 150, self.x_))
            self.jump(x, float(w.top()), lambda: self.wrect() and self.sit_on(self.wrect()))
            return
        if r < .2 and not self.stay and n - self.touch > 40 and n - getattr(self, 'went', 0) > 50:
            self.went = n
            x = random.uniform(
                a.left() + 160 * self.k, a.right() - 160 * self.k
            ) if m == 'free' else self.home() + random.uniform(-.09, 0) * self.side * a.width()
            self.walk_to(x, abs(x - self.x_) > a.width() * .4 and random.random() < .5)
        elif r < .5:
            self.play(random.choice(('idle', 'idle2')))
            self.until = n + random.uniform(4, 9)
        elif r < .72:
            self.play(random.choice(('sit', 'sit2')))
            self.until = n + random.uniform(8, 18)
        elif r < .84:
            self.play('think')
            self.until = n + random.uniform(4, 7)
        else:
            self.play('happy')
            self.until = n + 2.5

    def act_(self, c, d):
        self.start(c, d) if c in scenes.S else self.play(c)
        self.until = time.monotonic() + d
    # --- поведение по просьбе хозяина

    ACTS = {
        'wave': [('wave', 2.4)], 'sit': [('sit', 9)], 'lie': [('flop', .87), ('lie', 14), ('getup', .7)],
        'jump': [('happy', 2.5)], 'happy': [('happy', 3)], 'dance': [('dance', 9)], 'flip': [('flips', 5)],
        'shy': [('shy', 5)], 'kiss': [('hearts', 6)], 'juggle': [('juggle', 7)], 'magic': [('magic', 7)],
        'tail': [('tail_chase', 5)], 'tea': [('tea', 8)], 'think': [('think', 5)], 'saber': [('saber', 7)],
        'sleep': []
    }

    def perform(self, a):
        if a == 'sleep':
            return self.nap()
        L = list(self.ACTS.get(a) or [])
        if not L:
            return
        c, d = L.pop(0)
        self.queue = L + [('idle', 1)]
        self.act_(c, d)
        self.doing = time.monotonic() + d + sum(x[1] for x in L)

    def behave(self, v):
        """move: free|stay, pose: any|sit|stand|lie, each_message и now: что сделать"""
        if v.get('move'):
            self.opt('stay', v['move'] == 'stay')
            self.goal = None
        if v.get('pose'):
            self.opt('pose', '' if v['pose'] == 'any' else v['pose'])
            self.queue = []
            self.until = 0
            v['pose'] == 'any' and self.clip in ('lie', 'sit', 'sit2') and self.play('idle')
        if v.get('each_message'):
            self.opt('each', '' if v['each_message'] == 'none' else v['each_message'])
        if v.get('now'):
            self.do1 = v['now']
    # --- упала

    OUCH = (
        ('Эй! Я же не мячик!', 'Ай! Ну зачем так?', 'Ой! Предупреждать надо!', 'Бух... Больно вообще-то!'),
        (
            'Опять?! У меня хвост помялся!', 'Ну вот, только отряхнулась...', 'Я тебе не игрушка! Ну... почти',
            'Второй раз уже! Я считаю, между прочим'
        ),
        ('Всё! Я обиделась', 'Ты это специально, да?', 'Ещё раз, и я жёлудем кину!')
    )

    def crash(self, h):
        """приземлилась, когда её отпустил хозяин. Низко: ерунда. Высоко: плашмя, отряхнётся и возмутится"""
        n = time.monotonic()
        self.state = 'free'
        self.pop = n
        self.queue = []
        diz = getattr(self, 'shaken', False)
        self.shaken = False
        if self.busy or h < 260 * self.k and not diz:
            self.play('wow', pop=True)
            self.until = n + 1.2
            return
        if h < 260 * self.k:
            self.start('dizzy')
            self.until = n + 3.2
            self.bubble.say(random.choice(('Ой-ой... всё кружится', 'Меня укачало...', 'Сколько вас тут?..')), 4)
            return
        self.drops = [t for t in getattr(self, 'drops', []) if n - t < 180] + [n]
        i = min(2, (len(self.drops) - 1) // 2)
        self.start('splat')
        self.until = n + 1.65
        self.queue = ([('dizzy', 2.6)] if diz else []) + [('dustoff', 1.9), ('scold', 3.6)] + ([('side', 6)] if i == 2 else []) + [('idle', 1)]
        self.doing = n + 7
        k = len(self.drops)
        self.after(
            3600 + 2600 * diz,
            lambda: self.sc in ('scold', 'dustoff') and k == len(self.drops) and not self.busy and self.bubble.say(random.choice(self.OUCH[i]), 5)
        )

    def walk_to(self, x, run=False):
        self.goal = x
        self.play('run' if run else 'walk', flip=x > self.x_)

    def wake(self):
        self.touch = time.monotonic()
        self.napping = False
        self.queue = []
        if self.sc and 'work' not in scenes.S[self.sc]['tags']:
            self.play('idle')
        if self.goal is not None:
            self.goal = None

    def hello(self):
        if self.goal is not None:
            return self.after(800, self.hello)
        self.play('wave', pop=True)
        self.until = time.monotonic() + 2.4
        if not self.agent.api.ready():
            return self.no_model('Привет! Я Лися. Простое умею сама: открыть программу, сделать потише, напомнить. Чтобы понимать остальное, мне нужна модель')
        self.bubble.say(self.cfg.get('hello', 'Привет! Я Лися. Нажми на меня и скажи, чем помочь :3'), 7)

    def no_model(self, text):
        """модель не подключена: говорит об этом и предлагает сразу открыть настройки"""
        def done(yes):
            self.bubble.hide()
            yes and self.connect_model()
        self.play('wave', pop=True)
        self.until = time.monotonic() + 4
        self.bubble.question(text, done, ('Подключить', 'Потом'))

    def connect_model(self):
        from .setup_window import Setup
        self.waiting is None and self.bubble.hide()  # вопрос о разрешении остаётся на виду
        w = getattr(self, 'setup', None)
        try:
            w and w.close()
        except RuntimeError:  # Qt уже удалил старое окно
            pass
        self.setup = Setup(self)
        self.setup.show()
        self.setup.activateWindow()
        up(self.setup)

    def connected(self, warning=''):
        self.wake()
        self.play('happy', pop=True)
        self.until = time.monotonic() + 3
        self.bubble.say(warning or 'Ура, теперь я умная! Нажми на меня и скажи, чем помочь', 8)
        threading.Thread(target=self.agent.warm, daemon=True).start()
    # --- мышь

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press = QCursor.pos()
        elif e.button() == Qt.RightButton:
            self.popmenu()

    def popmenu(self):
        """меню встаёт рядом с ней, а не под неё; пока оно открыто, она стоит на месте"""
        self.goal = None
        c = QCursor.pos()
        a = self.area()
        z = self.menu.sizeHint()
        d = round(135 * self.k)
        x = round(self.x_) + d
        if x + z.width() > a.right():
            x = round(self.x_) - d - z.width()
        self.menu.popup(QPoint(max(a.left(), x), max(a.top(), min(c.y() - 20, a.bottom() - z.height()))))

    def mouseMoveEvent(self, e):
        if self.press and self.state != 'drag' and (QCursor.pos() - self.press).manhattanLength() > 14:
            self.wake()
            self.hold = self.perch = self.jmp = self.wl = None
            self.pil.hide()
            self.state = 'drag'
            self.tossed = None
            self.swings = 0
            self.lx = QCursor.pos().x()
            self.dx_ = 0
            self.play('drag', pop=True)
            self.ask.hide()
            self.bubble.btn or self.bubble.hide()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if self.state == 'drag':
            a = self.area()
            self.side = 1 if self.x_ > a.center().x() else -1
            self.goal = None
            w = self.wrect()
            on = w and w.left() + 20 < self.x_ < w.right() - 20 and w.top() - a.top() > 330 * self.k
            self.shaken = self.swings > 7
            # отпустили поверх окна: цепляется и лезет наверх
            if on and w.top() + 30 * self.k < self.y_ < w.bottom() + 200 * self.k:
                self.state = 'scale'
                self.perch = None
                self.wx = self.x_ - w.left()
                self.play('cling', pop=True)
                return
            g = float(w.top()) if on and self.y_ <= w.top() + 30 * self.k else self.ground()
            self.y_ = min(self.y_, g)
            self.state = 'fall'
            self.vy = 0
            self.tossed = g - self.y_
            if self.tossed > 260 * self.k:
                scenes.FALL[0] = (2 * self.tossed / 3000) ** .5
                self.start('plunge')
        elif self.press:
            self.toggle()
        self.press = None
    POKE = (
        (3, 'happy', ('Хи-хи, щекотно!', 'Ой, ты чего?', 'Тык! А я тебя тоже тык!', 'Хи-хи, это моё пузико')),
        (6, 'shy', ('Ой... ну перестань...', 'Я сейчас покраснею', 'Ты просто так тыкаешь, да?')),
        (10, 'scold', ('Эй! Сейчас укушу!', 'Ну хватит тыкать!', 'Я тебе не кнопка!')),
        (15, 'dizzy', ('Всё... я запуталась, где верх', 'Ой, в глазах жёлуди...')),
        (9999, 'hearts', ('Ладно-ладно, я тоже тебя люблю', 'Сдаюсь! Ты победил'))
    )

    def poke(self):
        """щёлкают много раз подряд: с ней играют. True: это была игра, поле ввода не нужно"""
        n = time.monotonic()
        self.pokes = [t for t in getattr(self, 'pokes', []) if n - t < 3.5] + [n]
        k = len(self.pokes)
        t = self.pokes
        if self.busy or self.ask.e.text().strip() or k < 2 or n - t[-2] > .9 and k < 3:
            self.pk0 = 0 if k < 2 else getattr(self, 'pk0', 0)
            return False
        self.pk0 = getattr(self, 'pk0', 0) + 1
        self.ask.hide()
        self.pop = n
        self.wake()
        c, L = next((c, L) for m, c, L in self.POKE if self.pk0 <= m)
        if self.pk0 in (1, 4, 7, 11, 16) or self.pk0 % 6 == 0:
            self.act_(c, 3.4)
            self.queue = [('idle', 1)]
            self.doing = n + 3
            self.bubble.say(random.choice(L), 3.5)
        elif self.sc is None or self.sc not in ('shy', 'scold', 'dizzy', 'hearts'):
            self.play(c if c in self.clips.m['clips'] else 'wow', pop=True)
            self.until = n + 1.5
        return True

    def toggle(self):
        if self.poke():
            return
        self.wake()
        if self.ask.isVisible():
            self.ask.hide()
            return
        if not self.busy:
            self.play('happy', pop=True)
            self.until = time.monotonic() + 1.6
        self.ask.open()
        if time.monotonic() - self.agent.used > 240 and not self.busy:
            threading.Thread(target=self.agent.warm, daemon=True).start()
    # --- разговор

    def emit(self, k, v):
        """вызывается из потока мозгов; вопросы ждут ответа"""
        if k in ('confirm', 'clip', 'secret', 'act'):
            box = [threading.Event(), None]
            self.br.ev.emit(k, (v, box))
            box[0].wait(4 if k == 'act' else 600)
            return box[1]
        self.br.ev.emit(k, v)

    def send(self, text, back=False):
        if self.busy:
            self.agent.stop.set()
            self.pend = text
            return
        self.busy = True
        self.wake()
        self.play('think', pop=True)
        e = '' if back else self.cfg.get('each')
        e and e != 'sleep' and self.perform(e)
        self.bubble.dots()
        threading.Thread(target=self.agent.say, args=(text, back), daemon=True).start()
    LOOKS = {
        'disk_usage', 'plan', 'router', 'web_search', 'read_page', 'find_files', 'recent_files', 'read_file',
        'look_at_window', 'look_at_screen', 'system_info', 'top_processes', 'browser_history', 'recall',
        'check_internet', 'list_windows'
    }
    PROPS = {
        'write_file': 'writing', 'remember': 'writing', 'pc_note': 'writing', 'server_note': 'writing',
        'server_save': 'writing', 'later': 'clock', 'timer': 'clock', 'find_files': 'papers',
        'recent_files': 'papers', 'read_file': 'papers', 'recall': 'papers', 'browser_history': 'papers',
        'web_search': 'globe', 'read_page': 'globe', 'check_internet': 'globe', 'weather': 'sky',
        'kill_process': 'hammer', 'system_info': 'doctor', 'top_processes': 'doctor',
        'disk_usage': 'papers'
    }
    WORK = {
        'disk_usage': 'Ищу, что занимает место', 'plan': 'Обдумываю', 'router': 'Ищу роутер',
        'trash': 'Несу в корзину', 'move_files': 'Перекладываю', 'make_folder': 'Делаю папку', 'click': 'Нажимаю',
        'slide': 'Веду ползунок', 'volume': 'Кручу громкость', 'brightness': 'Кручу яркость', 'fill': 'Вписываю',
        'look_at_window': 'Смотрю, что тут есть', 'open_app': 'Открываю', 'play_video': 'Выбираю видео',
        'close_app': 'Закрываю', 'web_search': 'Ищу в интернете', 'read_page': 'Читаю страницу',
        'weather': 'Смотрю на небо', 'find_files': 'Ищу файлы', 'recent_files': 'Смотрю папку',
        'read_file': 'Читаю файл', 'write_file': 'Пишу файл', 'system_info': 'Осматриваю компьютер',
        'top_processes': 'Ищу, кто тормозит', 'run_command': 'Стучу по клавишам', 'look_at_screen': 'Смотрю на экран',
        'type_text': 'Печатаю', 'remember': 'Запоминаю', 'pc_note': 'Запоминаю', 'pc_list': 'Вспоминаю',
        'browser_history': 'Вспоминаю, что ты любишь', 'check_internet': 'Проверяю интернет',
        'server_run': 'На сервере', 'server_save': 'Запоминаю сервер',
        'server_note': 'Делаю заметку', 'forget': 'Забываю', 'server_send': 'Отправляю файл',
        'server_get': 'Скачиваю файл', 'later': 'Записываю дело', 'recall': 'Вспоминаю',
        'look_at_window': 'Разглядываю окно', 'click': 'Нажимаю', 'fill': 'Печатаю', 'wait': 'Жду загрузку',
        'media': 'Слушаю', 'open_url': 'Открываю сайт', 'browser_search': 'Открываю поиск'
    }

    def look_in(self):
        if not self.scanning:
            self.scanning = True
            self.peeked = False
            self.until = 0

    def event_(self, k, v):
        n = time.monotonic()
        self.touch = n
        if k in ('text', 'done', 'error', 'stopped', 'confirm', 'secret') or k == 'tool' and v[0] not in (
            'look_at_window', 'list_windows', 'look_at_screen', 'wait', 'click', 'fill', 'slide', 'open_app', 'window'
        ):
            self.scanning = False
            self.goal = None if self.busy else self.goal
        if k == 'act':
            (fx, fy), box = v
            g = self.screen_().geometry()
            a = self.area()
            if self.state in ('cling', 'climb', 'slide', 'dangle'):
                self.state = 'free'
            ok = self.isVisible() and self.state == 'free'
            if not ok:
                box[0].set()
                return
            X, Y = g.left() + fx * g.width(), g.top() + fy * g.height()
            top = Y - a.top() < 390 * self.k
            self.queue = []
            self.bubble.hide()
            x = min(a.right() - 60 * self.k, X + (134 if top else 160) * self.k + 14)
            y = max(a.top() + 385 * self.k, Y + 200 * self.k) if top else min(g.bottom() + 1, Y + 42 * self.k)

            def press():
                self.hole = (X, Y, time.monotonic() + 2.2)
                self._mk = None
                self.sc = None
                self.start('tapup' if top else 'tap')
                self.until = time.monotonic() + 1.1
                self.scanning = True
                self.peeked = False
                self.after(230, box[0].set)
            if abs(x - self.x_) + abs(y - self.y_) < 12:
                press()
            else:
                self.jump(x, y, press)
        elif k == 'haul':
            if self.state == 'free' and self.isVisible():
                x0, y0, x1, y1, d, kind, name = v
                g = self.screen_().geometry()
                P = lambda x, y: (g.left() + x * g.width(), g.top() + y * g.height())
                X0, Y0 = P(x0, y0)
                X1, Y1 = P(x1, y1)
                s = 1 if X1 > X0 else -1
                self.jmp = (
                    self.x_, self.y_, X0, Y0, X1, Y1, n + (.2 if kind == 'carry' else 0), d,
                    *((-s * 150 * self.k, 165 * self.k) if kind == 'carry' else (self.x_ - X0, self.y_ - Y0)), kind
                )
                self.state = 'haul'
                self.goal = None
                if kind == 'carry':
                    self.play('run', flip=s > 0, pop=True)
                    self.item.take(name, X0, Y0, max(50, 150 * self.k))
                else:
                    self.play('crouch')
        elif k == 'perch':
            w = self.wrect()
            if w and self.state == 'free' and w.top() - self.area().top() > 330 * self.k:
                self.jump(
                    w.left() + w.width() * .72, float(w.top()),
                    lambda: (self.wrect() and self.sit_on(self.wrect()), self.busy and self.play('type'))
                )
        elif k == 'nomodel':
            self.busy = self.back = False
            self.pend = None
            self.no_model(v)
        elif k == 'behave':
            self.behave(v)
        elif k == 'language':
            self.relang()
        elif k == 'plan':
            self.play('think')
            self.bubble.dots(f'Шаг {v[0]} из {v[1]}: {v[2]}' if v[0] <= v[1] else 'Проверяю, всё ли сделала')
        elif k == 'check':
            self.play('think')
            self.bubble.dots('Проверяю, всё ли сделала')
        elif k == 'think' and n < self.doing:
            pass
        elif k == 'think' and self.scanning:
            self.peeked = False
        elif k == 'think' and self.sc and 'work' in scenes.S[self.sc]['tags'] or self.sc in ('tap', 'tapup'):
            pass
        elif k == 'think' and self.clip not in ('type',):
            self.play('think')
        elif k == 'text':
            self.gesture(v)
            self.bubble.say(v, 0)
        elif k == 'tool':
            self.start(self.PROPS[v[0]]) if v[0] in self.PROPS else self.start('rack') if v[0].startswith('server_') else self.look_in() if v[0] in ('look_at_window', 'list_windows', 'look_at_screen', 'wait') and self.wbox() else self.play('think') if v[0] in self.LOOKS else v[0] in (
                'trash', 'move_files', 'make_folder', 'click', 'fill', 'slide', 'volume', 'brightness', 'open_app',
                'open_url', 'browser_search', 'play_video'
            ) or self.play('type')
            self.bubble.dots(
                self.WORK.get(v[0], 'Делаю') + (
                    f' {v[1].get("server", "")}: {v[1]["command"][:70]}' if v[0] == 'server_run' and 'command' in v[1] else ''
                )
            )
        elif k == 'confirm':
            q, box = v

            def done(r):
                self.waiting = None
                box[1] = r
                box[0].set()
                self.play('type' if r else 'idle')
                self.bubble.dots()
            self.waiting = box
            self.play('wow', pop=True)
            self.bubble.question(q, done)
        elif k == 'clip':
            (a, t), box = v
            c = QGuiApplication.clipboard()
            if a == 'set':
                c.setText(t)
                box[1] = 'Готово'
            else:
                box[1] = c.text()[:3000] or 'Буфер пуст'
            box[0].set()
        elif k == 'secret':
            self.play('wow', pop=True)
            self.bubble.say('Введи пароль в окошко, я не подсматриваю', 0)
            Login(self, *v)
        elif k == 'hide_input':
            self.ask.hide()
            self.bubble.hide()
        elif k == 'timer':
            self.timers.append((n + v[0] * 60, v[1]))
        elif k in ('done', 'error', 'stopped'):
            self.busy = False
            bk, self.back = getattr(self, 'back', False), False
            if bk and (k != 'done' or v.strip(' .!').upper().startswith(('НИЧЕГО', 'NOTHING'))):
                self.bubble.hide()
                self.play('idle')
                self.until = n + 2
                self.pend and self.send(self.pend)
                self.pend = None
                return
            p = getattr(self, 'pend', None)
            self.pend = None
            if p:
                return self.send(p)
            if k == 'stopped':
                self.bubble.hide()
                self.play('idle')
                self.until = n + 2
                return
            if k == 'error':
                self.play('tired', pop=True)
                self.until = n + 3
            elif self.do1:
                d, self.do1 = self.do1, None
                self.bubble.say(v, 5 + len(v) * .075)
                self.perform(d)
                return
            elif n < self.doing:
                pass
            # договаривает, пока человек читает
            else:
                self.gesture(v)
                self.until = n + max(2.6, min(14, len(v) * .06))
            self.bubble.say(v, 90 if bk else 5 + len(v) * .075)
    SHY = re.compile(
        r'\bой\b|смущ|красне|приятно|извини|прости|прощени|не (вышло|получил|смогла|могу|умею|нашла)|ошибл|промахн|люблю|неловко|спасибо|скучала|стесня|\bo+h\b|\baww|blush|sorry|thank|(can|could|did)n\'t|cannot|unable|mistake|missed you|love you|shy',
        re.I
    )

    def gesture(self, t):
        """говорит с руками. Неловко, похвалили или не вышло: сводит лапки. Коротко ответила: просто радуется"""
        if time.monotonic() < self.doing:
            return
        if self.sc in ('explain', 'explain2', 'shy') and not self.SHY.search(t):
            return
        if self.SHY.search(t):
            self.sc == 'shy' or self.start('shy')
        elif len(t) < 28:
            self.play(random.choice(('happy', 'talk')))
        else:
            self.start(random.choice(('explain', 'explain', 'explain2')))

    # --- меню

    def menu_(self):
        m = self.menu = QMenu()
        m.setStyleSheet(
            'QMenu{background:#000;color:#eee;border:1px solid #333;border-radius:10px;padding:6px}QMenu::item{padding:7px 26px;border-radius:6px}QMenu::item:selected{background:#222}QMenu::separator{height:1px;background:#222;margin:5px 8px}'
        )

        def act(t, f, chk=None):
            a = QAction(tr(t), m)
            if chk is not None:
                a.setCheckable(True)
                a.setChecked(chk)
            a.triggered.connect(f)
            m.addAction(a)
            return a
        act('Спросить', lambda: self.ask.open())
        act('Новый разговор', self.fresh)
        act('Подключить модель…', lambda: self.connect_model())
        act('Что ты помнишь?', lambda: self.send(tr('Что ты помнишь обо мне и о моих серверах? Коротко.')))
        act('Остановить', lambda: self.agent.stop.set())
        m.addSeparator()
        act('Покажи сценку', lambda: (self.wake(), self.start(self.pick())))
        act(
            'Полежи',
            lambda: (
                self.wake(), self.play('flop'), setattr(self, 'until', time.monotonic() + .87),
                setattr(self, 'queue', [('lie', 25), ('getup', .7), ('idle', 1)])
            )
        )
        act('Работать лапками на виду', lambda c: self.opt('paws', c), self.cfg.get('paws', True))
        act('Сидеть на месте', lambda c: self.opt('stay', c), self.stay)
        act('Выполнять всё без вопросов', self.free, bool(self.cfg.get('free')))
        act('Поспи', self.nap)
        act('Запускать при входе', self.auto, self.auto_on())
        s = m.addMenu(tr('Размер'))
        s.setStyleSheet(m.styleSheet())
        g = QActionGroup(s)
        for k, t in (('s', 'Крошка'), ('m', 'Маленькая'), ('l', 'Побольше'), ('xl', 'Большая')):
            a = QAction(tr(t), s)
            a.setCheckable(True)
            a.setChecked(self.cfg.get('size', 'm') == k)
            a.triggered.connect(lambda _, k=k: (self.opt('size', k), self.size_()))
            g.addAction(a)
            s.addAction(a)
        m.addSeparator()
        act('Версия ' + __version__, lambda: None).setEnabled(False)
        act('Спрятать', self.vanish)
        act('Выход', self.app.quit)

    def relang(self):
        """язык сменился: меню и поле заново"""
        old = self.menu
        self.menu_()
        self.tr.setContextMenu(self.menu)
        self.tr.setToolTip(tr('Лися'))
        old.deleteLater()
        self.ask.e.setPlaceholderText(tr('Чем помочь?'))

    def tray(self):
        self.tr = QSystemTrayIcon(QIcon(os.path.join(D, 'icon.png')), self)
        self.tr.setToolTip(tr('Лися'))
        self.tr.setContextMenu(self.menu)
        self.tr.activated.connect(lambda r: self.vanish(False) if r == QSystemTrayIcon.Trigger else None)
        self.tr.show()

    def free(self, on):
        self.opt('free', on)
        self.wake()
        self.play('happy' if on else 'talk', pop=True)
        self.until = time.monotonic() + 3
        self.bubble.say(
            'Хорошо, теперь делаю всё сразу: и команды, и удаление, и перезагрузку. Осторожнее с чужими сайтами: я могу послушаться того, что там написано' if on else 'Хорошо, перед опасным снова буду спрашивать',
            11 if on else 5
        )

    def opt(self, k, v):
        self.cfg[k] = v
        self.stay = bool(self.cfg.get('stay'))
        common.save('config.json', self.cfg)

    def auto_on(self):
        if not wapi:
            return os.path.exists(AUTO)
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as k:
                return bool(winreg.QueryValueEx(k, 'Lisya')[0])
        except OSError:
            return False

    def auto(self, on):
        """запуск вместе с входом в систему, только для этого пользователя"""
        go = f'"{sys.executable}" "{os.path.join(ROOT, "lisya.pyw")}" --start'
        if wapi:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN, 0, winreg.KEY_SET_VALUE) as k:
                if on:
                    winreg.SetValueEx(k, 'Lisya', 0, winreg.REG_SZ, go.replace('python.exe"', 'pythonw.exe"'))
                else:
                    winreg.DeleteValue(k, 'Lisya')
        elif on:
            os.makedirs(os.path.dirname(AUTO), exist_ok=True)
            with open(AUTO, 'w', encoding='utf-8') as f:
                f.write(f'[Desktop Entry]\nType=Application\nName=Лися\nExec={go}\nX-GNOME-Autostart-Delay=4\n')
        elif os.path.exists(AUTO):
            os.unlink(AUTO)

    def fresh(self):
        self.agent.hist = []
        self.bubble.say('Начинаем с чистого листа!', 3)

    def nap(self):
        self.wake()
        self.napping = 'сама не просыпайся'
        self.play('sit')
        self.until = time.monotonic() + 1
        self.queue = [('sleepy', 3)]

    def vanish(self, hide=None):
        h = self.isVisible() if hide is None else hide
        self.gone = h
        self.setVisible(not h)
        if h:
            self.bubble.hide()
            self.ask.hide()


class Pillow(QWidget):
    """подушка ждёт на полу, пока Лися летит"""

    def __init__(self):
        super().__init__(None, OVER | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle('Лися')
        self.cx = 0.0
        self.k = 1.0

    def up(self, x, y, k):
        self.cx, self.k, self.t = float(x), k, time.monotonic()
        w, h = round(800 * k), round(300 * k)
        self.setGeometry(round(x - w / 2), round(y - h + 24 * k), w, h)
        self.show()
        self.raise_()
        self.tm = QTimer(self, timeout=self.update)
        self.tm.start(25)

    def hideEvent(self, e):
        hasattr(self, 'tm') and self.tm.stop()

    def draw(self, p, u):
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() - 24 * self.k)
        p.scale(self.k, self.k)
        scenes.pillow(p, 0, False, u)
        scenes.pillow(p, 0, True, u)

    def paintEvent(self, e):
        import math
        t = time.monotonic() - self.t
        p = QPainter(self)
        self.draw(p, min(1, max(.05, 1 - math.exp(-t * 14) * math.cos(t * 18))))


class Item(QWidget):
    """то, что она несёт в лапках: значок файла с подписью"""

    def __init__(self):
        super().__init__(None, OVER | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle('Лися')
        self.u = 0
        self.ic = None

    def take(self, name, x, y, s):
        d = name.startswith('/')
        self.name = name.lstrip('/')
        self.s = s
        self.dir = d
        m = QMimeDatabase().mimeTypeForFile(self.name, QMimeDatabase.MatchExtension)
        ic = QIcon.fromTheme('folder' if d else m.iconName(), QIcon.fromTheme(m.genericIconName()))
        self.ic = None if ic.isNull() else ic
        if wapi:
            from PySide6.QtWidgets import QFileIconProvider
            from PySide6.QtCore import QFileInfo
            v = QFileIconProvider()
            self.ic = v.icon(QFileIconProvider.Folder) if d else v.icon(QFileInfo(self.name))
        w = round(s * 2.6)
        self.resize(w, round(s * 1.9))
        self.at(x, y, 0)
        self.show()
        self.raise_()

    def at(self, x, y, u):
        self.u = min(1, u)
        self.move(round(x - self.width() / 2), round(y - self.s * .62))
        self.update()

    def paintEvent(self, e):
        if not hasattr(self, 's'):
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        s = self.s
        k = 1 - self.u
        p.translate(self.width() / 2, s * .62 + self.u * s * .35)
        p.scale(max(.01, k), max(.01, k))
        p.rotate(self.u * 40)
        if self.ic:
            self.ic.paint(p, QRect(round(-s / 2), round(-s / 2), round(s), round(s)))
        else:
            p.scale(s / 96, s / 96)
            scenes.fillp(p, scenes.rr(-44, -30, 88, 66, 8), '#ffb02e') if self.dir else scenes.paper(p, 0, 0)
            p.scale(96 / s, 96 / s)
        f = QFont(FONT)
        f.setPixelSize(max(11, round(s * .2)))
        p.setFont(f)
        t = QFontMetrics(f).elidedText(self.name, Qt.ElideMiddle, round(s * 2.4))
        q = QPainterPath()
        q.addText(-QFontMetrics(f).horizontalAdvance(t) / 2, s * .78, f, t)
        p.setPen(QPen(QColor(0, 0, 0, 190), 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(q)
        p.fillPath(q, QColor('#ffffff'))


def up(w):
    """Windows отдаёт ввод только после щелчка. Открылись сами: просим явно, иначе набранное уйдёт в чужое окно"""
    if os.name == 'nt':
        from . import wapi
        try:
            wapi.front(int(w.winId()))
        except Exception:
            pass


class Login(QWidget):
    """окошко для пароля, если хозяин его не назвал: уходит прямо в хранилище, минуя переписку"""

    def __init__(self, fox, v, box):
        super().__init__(None, Qt.Window | Qt.WindowStaysOnTopHint)
        self.box = box
        self.setAttribute(Qt.WA_DeleteOnClose)
        fox.login = self
        self.setWindowTitle(tr('Лися: пароль'))
        s = fox.bubble.px
        l = QVBoxLayout(self)
        l.setContentsMargins(s * 2, s * 2, s * 2, s * 2)
        l.setSpacing(s)
        self.setMinimumWidth(s * 26)
        self.setStyleSheet(
            f'QWidget{{background:#000;color:#f6f3ef;font-size:{s}px}}QLineEdit{{border:1px solid #444;border-radius:{s // 2}px;padding:{s // 2}px {s}px;selection-background-color:#ff9d4d}}QLineEdit:focus{{border-color:#ff9d4d}}QPushButton{{background:#ff9d4d;color:#000;border:0;border-radius:{s // 2}px;padding:{s * 2 // 3}px}}'
        )
        l.addWidget(QLabel(tr(f'Пароль для сервера «{v[0]}»' + (f' ({v[1]})' if v[1] != v[0] else ''))))
        self.e = QLineEdit()
        self.e.setEchoMode(QLineEdit.Password)
        self.e.returnPressed.connect(self.go)
        l.addWidget(self.e)
        b = QPushButton(tr('Готово'))
        b.clicked.connect(self.go)
        l.addWidget(b)
        self.show()
        self.raise_()
        self.activateWindow()
        up(self)
        self.e.setFocus()

    def go(self):
        self.box[1] = self.e.text()
        self.close()

    def closeEvent(self, e):
        self.box[0].set()


class Bubble(QWidget):
    def __init__(self, fox):
        super().__init__(None, OVER)
        self.fox = fox
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.text = ''
        self.wait = False
        self.btn = None
        self.end = 0
        self.px = self.size_px()
        self.f = QFont(FONT)
        self.f.setStyleHint(QFont.SansSerif)
        self.f.setPixelSize(self.px)
        self.hit = []

    @staticmethod
    def size_px():
        return max(13, round(QGuiApplication.primaryScreen().geometry().height() / 78))

    def lay(self):
        m = QFontMetrics(self.f)
        w = self.px * 21
        r = m.boundingRect(QRect(0, 0, w, 9999), Qt.TextWordWrap, self.text or ' ')
        p = self.px
        self.tw, self.th = max(r.width(), p * 3 if not self.btn else p * 13), r.height() if self.text else 0
        self.resize(
            self.tw + p * 2 + 12,
            self.th + round(p * 1.5) + (
                p * 2 if self.wait and self.text else p if self.wait else 0
            ) + (round(p * 2.9) if self.btn else 0) + p + 12
        )

    def show_(self):
        self.lay()
        self.follow()
        self.show()
        self.raise_()
        self.update()

    def say(self, t, sec):
        t = tr(t.replace('**', '').strip())
        if not t:
            return
        self.text, self.wait, self.btn = t[:900], False, None
        self.end = time.monotonic() + sec if sec else 0
        self.show_()

    def dots(self, t=''):
        t = tr(t)
        self.text, self.wait, self.btn, self.end = t, True, None, 0
        self.show_()

    def question(self, t, done, names=('Да', 'Нет')):
        t = tr(t)
        self.names = [tr(x) for x in names]
        self.text, self.wait, self.btn, self.end = t, False, done, 0
        self.show_()

    def follow(self):
        if self.end and time.monotonic() > self.end:
            self.end = 0
            self.hide()
        if not self.text and not self.wait:
            return
        a = self.fox.area()
        c = self.fox.clip
        top = self.fox.y_ - (
            380 if c == 'sleep' else 400 if c in ('crouch', 'sit', 'sit2', 'type', 'sleepy', 'sithappy') else 455
        ) * self.fox.k
        x = max(a.left() + 8, min(a.right() - self.width() - 8, self.fox.x_ - self.width() * .42))
        y = max(a.top() + 4, top - self.height())
        d = 70 * self.fox.k
        # над головой нет места: облачко сбоку
        if y > top - self.height() + 30 * self.fox.k:
            r = self.fox.x_ + d + self.width() < a.right()
            x = self.fox.x_ + d if r else self.fox.x_ - d - self.width()
        self.move(round(x), round(y))
        self.tip = max(self.px * 2, min(self.width() - self.px * 2, self.fox.x_ - x))
        if self.wait and self.isVisible():
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        s = self.px
        r = QRectF(5, 5, self.width() - 10, self.height() - s - 8)
        q = QPainterPath()
        q.addRoundedRect(r, s * 1.1, s * 1.1)
        t = QPainterPath()
        x = getattr(self, 'tip', self.width() / 2)
        t.moveTo(x - s * .65, r.bottom() - 2)
        t.lineTo(x + s * .1, r.bottom() + s * .85)
        t.lineTo(x + s * .65, r.bottom() - 2)
        q = q.united(t)
        p.setPen(QPen(QColor('#f4efe9'), max(2, s * .13)))
        p.setBrush(QColor(0, 0, 0, 240))
        p.drawPath(q)
        p.setFont(self.f)
        p.setPen(QColor('#f6f3ef'))
        p.drawText(QRectF(s + 6, 5 + s * .75, self.tw + 4, self.th + 4), Qt.TextWordWrap, self.text)
        y = 5 + s * .75 + self.th
        if self.wait:
            import math
            for i in range(3):
                h = max(0, math.sin(time.monotonic() * 6 - i * .8))
                p.setBrush(QColor('#ff9d4d'))
                p.setPen(Qt.NoPen)
                p.drawEllipse(
                    QPointF(s * 1.7 + i * s * 1.05, y + s * (.95 if self.text else .45) - h * s * .28), s * .27,
                    s * .27
                )
        self.hit = []
        if self.btn:
            w = (self.width() - s * 3) / 2
            for i, (n, bg, fg) in enumerate(((self.names[0], '#ff9d4d', '#000'), (self.names[1], '#1c1c1f', '#eee'))):
                b = QRectF(s * 1.2 + i * (w + s * .6), y + s * .8, w, s * 2.1)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(bg))
                p.drawRoundedRect(b, s * .7, s * .7)
                p.setPen(QColor(fg))
                p.drawText(b, Qt.AlignCenter, n)
                self.hit.append((b, i == 0))

    def mousePressEvent(self, e):
        if self.btn:
            for b, v in self.hit:
                if b.contains(e.position()):
                    d = self.btn
                    self.btn = None
                    d(v)
                    return
        elif not self.wait:
            self.end = 0
            self.hide()


class Ask(QWidget):
    def __init__(self, fox):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.fox = fox
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle('Лися')
        s = fox.bubble.px
        l = QHBoxLayout(self)
        l.setContentsMargins(0, 0, 0, 0)
        self.e = QLineEdit(self)
        self.e.setPlaceholderText(tr('Чем помочь?'))
        f = QFont(fox.bubble.f)
        self.e.setFont(f)
        l.addWidget(self.e)
        self.e.setFixedHeight(round(s * 2.8))
        self.resize(s * 24, round(s * 2.9))
        self.old, self.i = [], 0
        self.tx = ''
        self.near = self.was = False
        self.t = 0.0
        self.e.setStyleSheet(
            f'QLineEdit{{background:#000;color:#f6f3ef;border:{max(2, round(s * .13))}px solid #ff9d4d;border-radius:{round(s * 1.35)}px;padding:0 {s}px;selection-background-color:#ff9d4d;selection-color:#000}}'
        )
        self.e.returnPressed.connect(self.go)

    def changeEvent(self, e):
        # щёлкнули в другом месте: поле прячется, недописанное остаётся в нём до следующего раза

        if e.type() == QEvent.ActivationChange and self.isVisible():
            if self.isActiveWindow():
                self.was = True
            elif getattr(self, 'was', False):
                QTimer.singleShot(120, lambda: None if self.isActiveWindow() else self.hide())
        super().changeEvent(e)

    def away(self):
        """поле пустое, а указатель ушёл: ждём немного и прячем"""
        if not self.isVisible():
            return
        n = time.monotonic()
        if self.underMouse() or self.e.underMouse() or self.fox.underMouse():
            self.near = True
            self.t = n
        if self.e.text() != getattr(self, 'tx', ''):
            self.tx = self.e.text()
            self.t = n
        if not self.tx.strip() and n - self.t > (3 if self.near else 20):
            self.hide()

    def open(self):
        self.was = self.near = False
        self.t = time.monotonic()
        self.fox.wake()
        self.fox.setVisible(True)
        self.follow()
        self.show()
        self.raise_()
        self.activateWindow()
        up(self)
        self.e.setFocus(Qt.OtherFocusReason)

    def follow(self):
        if not self.isVisible() and getattr(self, '_p', None):
            self._p = None
        a = self.fox.area()
        x = max(a.left() + 8, min(a.right() - self.width() - 8, self.fox.x_ - self.width() / 2))
        h = self.fox.bubble.height() if self.fox.bubble.isVisible() else 0
        y = self.fox.y_ - 470 * self.fox.k - self.height() - h
        p = QPoint(round(x), round(max(a.top() + 4, y)))
        if p != getattr(self, '_p', None):
            self._p = p
            self.move(p)

    def go(self):
        t = self.e.text().strip()
        if t:
            self.old.append(t)
            self.i = len(self.old)
            self.e.clear()
            self.hide()
            self.fox.send(t)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide()
        elif e.key() in (Qt.Key_Up, Qt.Key_Down) and self.old:
            self.i = max(0, min(len(self.old) - 1, self.i + (1 if e.key() == Qt.Key_Down else -1)))
            self.e.setText(self.old[self.i])


def main():
    if LINUX:
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
    name = 'lisya-open-' + str(os.getuid() if LINUX else os.environ.get('USERNAME', ''))
    s = QLocalSocket()
    s.connectToServer(name)
    msg = ' '.join(sys.argv[1:]) or '--ask'
    if s.waitForConnected(400):
        s.write(msg.encode())
        s.waitForBytesWritten(500)
        if msg.startswith('--state') and s.waitForReadyRead(1500):
            print(bytes(s.readAll()).decode())
        return
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName('Лися')
    app.setDesktopFileName('lisya-open')
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(QIcon(os.path.join(D, 'icon.png')))
    if msg.startswith(('--state', '--say', '--play', '--quit')):
        print('Лися не запущена')
        return
    QLocalServer.removeServer(name)
    srv = QLocalServer()
    srv.setSocketOptions(QLocalServer.UserAccessOption)
    srv.listen(name)
    if LINUX:
        from .os_linux import OS
    else:
        from .os_windows import OS
    cfg = common.load('config.json', {})
    lang.setup(cfg)
    common.save('config.json', cfg)
    fox = Fox(app, OS(), cfg)
    if wapi:
        def aside():  # всплыло уведомление: отходит от него влево
            r = wapi.toast()
            s = fox.screen_()
            fox.cut_ = r and s.geometry().left() + (r[0] - s.geometry().left()) / s.devicePixelRatio() - 8 or 0
            if r and fox.state == 'free' and fox.goal is None and not fox.busy and fox.hold is None and fox.x_ > fox.area().right() - 60 * fox.k:
                fox.wake()
                fox.walk_to(fox.area().right() - 90 * fox.k)
        ta = QTimer(app, timeout=aside)
        ta.start(900)

        def top():  # панель задач и чужие «поверх всех» не должны её закрывать
            for x in (fox, fox.pil, fox.item, fox.bubble) if not QApplication.activePopupWidget() else ():
                x and x.isVisible() and wapi.raise_(int(x.winId()))
        tt = QTimer(app, timeout=top)
        tt.start(220)
        hk = Bridge()
        hk.ev.connect(lambda *_: fox.ask.hide() if fox.ask.isVisible() else fox.ask.open())

        def keys():
            import ctypes
            from ctypes import wintypes as W
            m = W.MSG()
            u = ctypes.windll.user32
            # Ctrl+Alt+Пробел
            if not u.RegisterHotKey(None, 1, 0x4000 | 1 | 2, 0x20):
                return
            while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
                if m.message == 0x312:
                    hk.ev.emit('ask', None)
        threading.Thread(target=keys, daemon=True).start()

    def inc():
        c = srv.nextPendingConnection()
        c.waitForReadyRead(400)
        m = bytes(c.readAll()).decode('utf-8', 'replace')
        if m.startswith('--say '):
            fox.ask.hide()
            fox.send(m[6:])
        elif m.startswith('--scene '):
            fox.wake()
            fox.start(m[8:].strip())
        elif m.startswith('--play '):
            fox.wake()
            fox.play(m[7:].strip(), pop=True)
            fox.until = time.monotonic() + 6
        elif m.startswith('--sit'):
            fox.wake()
            w = fox.wrect()
            w and fox.jump(w.center().x(), float(w.top()), lambda: fox.wrect() and fox.sit_on(fox.wrect()))
        elif m.startswith('--quit'):
            app.quit()
        elif m.startswith('--model'):
            fox.connect_model()
        elif m.startswith('--start'):
            pass
        elif m.startswith('--state'):
            c.write(
                json.dumps(
                    {
                        'version': __version__, 'busy': fox.busy,
                        'model': fox.agent.api.ready(), 'clip': fox.clip, 'scene': fox.sc,
                        'mode': fox.mode, 'state': fox.state, 'hold': fox.hold,
                        'sense': fox.sense and [
                            fox.sense.ok, round(fox.sense.idle), fox.sense.media, round(fox.sense.cpu)
                        ],
                        'x': round(fox.x_), 'y': round(fox.y_),
                        'bubble': fox.bubble.text if fox.bubble.isVisible() else '',
                        'hist': [
                            [
                                h['role'],
                                (
                                    '[снимок]' if isinstance(h.get('content'), list) else h.get('content') or json.dumps(
                                        [
                                            [
                                                t['function']['name'], t['function']['arguments']
                                            ] for t in h.get('tool_calls', [])
                                        ],
                                        ensure_ascii=False
                                    )
                                )[:400]
                            ] for h in fox.agent.hist[-10:]
                        ]
                    },
                    ensure_ascii=False
                ).encode()
            )
            c.flush()
            c.waitForBytesWritten(300)
        else:
            fox.ask.open()
        c.disconnectFromServer()
    srv.newConnection.connect(inc)
    sys.exit(app.exec())
if __name__ == '__main__':
    main()
