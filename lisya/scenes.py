"""Сценки Лиси: реквизит рисуется кодом поверх её кадров. Единицы те же, что у кадров: (0,0) это место под ногами, вверх минус.
Каждая сценка это функция f(p, t, l): l = 'wb' позади всего, 'bb' позади неё, 'bf' перед ней (двигаются вместе с телом), 'wf' впереди всего."""
import math, random
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainterPath, QPen, QRadialGradient, QPolygonF
INK = QColor('#4a2418')
S = {}
sin, cos, pi = math.sin, math.cos, math.pi


def scene(dur, clip, pad=(60, 60, 60, 20), tags='', pose=None, seq=None):
    def w(f):
        S[f.__name__] = {'seq': seq, 'f': f, 'dur': dur, 'clip': clip, 'pad': pad, 'tags': tags.split(), 'pose': pose}
        return f
    return w


def ink(p, path, fill, w=6, white=True):
    """предмет в стиле наклейки: белая кайма, тёмный контур, заливка"""
    p.setBrush(Qt.NoBrush)
    if white:
        p.setPen(QPen(QColor(255, 250, 244), w + 9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(path)
    p.setPen(QPen(INK, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(fill) if isinstance(fill, str) else fill)
    p.drawPath(path)


def poly(*a, close=True):
    q = QPainterPath(QPointF(*a[0]))
    [q.lineTo(*b) for b in a[1:]]
    close and q.closeSubpath()
    return q


def ell(x, y, rx, ry=None):
    q = QPainterPath()
    q.addEllipse(QPointF(x, y), rx, ry or rx)
    return q


def rr(x, y, w, h, r=10):
    q = QPainterPath()
    q.addRoundedRect(QRectF(x, y, w, h), r, r)
    return q


def fillp(p, path, c, a=255):
    c = QColor(c)
    c.setAlpha(int(max(0, min(255, a))))
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawPath(path)


def line(p, x, y, x2, y2, c, w, a=255):
    c = QColor(c)
    c.setAlpha(int(max(0, min(255, a))))
    p.setPen(QPen(c, w, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x, y), QPointF(x2, y2))


def heart(x, y, s):
    q = QPainterPath(QPointF(x, y + s))
    q.cubicTo(x - 2 * s, y - .3 * s, x - s, y - 1.5 * s, x, y - .4 * s)
    q.cubicTo(x + s, y - 1.5 * s, x + 2 * s, y - .3 * s, x, y + s)
    return q


def star(x, y, r, k=.45, n=5, a=0):
    return poly(
        *[
            (
                x + (r if i % 2 == 0 else r * k) * sin(a + i * pi / n),
                y - (r if i % 2 == 0 else r * k) * cos(a + i * pi / n)
            ) for i in range(2 * n)
        ]
    )


def rnd(i, s=0):
    return random.Random(i * 7919 + s * 104729).random()


def fade(u, a=.15, b=.25):
    return max(0, min(1, u / a, (1 - u) / b))


def at(p, x, y, r=0, s=1.0, f=None):
    p.save()
    p.translate(x, y)
    p.rotate(r)
    p.scale(s, s)
    f()
    p.restore()


def acorn(p, x, y, s=1.0, r=0):
    def f():
        q = QPainterPath(QPointF(-17, -4))
        q.cubicTo(-17, 18, -6, 26, 0, 31)
        q.cubicTo(6, 26, 17, 18, 17, -4)
        q.closeSubpath()
        ink(p, q, '#d98a3c', 4.5)
        c = QPainterPath(QPointF(-22, -3))
        c.cubicTo(-22, -26, 22, -26, 22, -3)
        c.closeSubpath()
        ink(p, c, '#8a5230', 4.5, False)
        line(p, 0, -20, 3, -30, INK, 6)
    at(p, x, y, r, s, f)


def note(p, x, y, s, c, a, two=False):
    def f():
        for w, k in ((10, QColor(255, 250, 244)), (0, QColor(c))):
            k.setAlpha(int(a))
            p.setPen(QPen(k, w + 5))
            p.setBrush(k)
            p.drawLine(QPointF(9, 0), QPointF(9, -42))
            p.setPen(QPen(k, w) if w else Qt.NoPen)
            p.drawEllipse(QPointF(0, 0), 11, 8)
            if two:
                p.setPen(QPen(k, w + 5))
                p.drawLine(QPointF(39, -6), QPointF(39, -48))
                p.drawLine(QPointF(9, -42), QPointF(39, -48))
                p.setPen(QPen(k, w) if w else Qt.NoPen)
                p.drawEllipse(QPointF(30, -6), 11, 8)
            else:
                p.setPen(QPen(k, w + 5, Qt.SolidLine, Qt.RoundCap))
                p.drawLine(QPointF(9, -42), QPointF(24, -28))
    at(p, x, y, 0, s, f)


def cloud(p, x, y, s, c='#dfe6f2'):
    q = QPainterPath()
    q.setFillRule(Qt.WindingFill)
    for a, b, r in ((-75, 8, 38), (-30, -18, 52), (32, -12, 46), (78, 10, 34), (0, 14, 48)):
        q.addEllipse(QPointF(a, b), r, r * .8)
    at(p, x, y, 0, s, lambda: ink(p, q.simplified(), c, 6))


def glasses3d(p, y=-243, x=-9):
    ink(p, rr(x - 82, y - 26, 164, 50, 14), '#f7f3ee', 6)
    fillp(p, rr(x - 70, y - 17, 60, 33, 9), '#e8415a', 235)
    fillp(p, rr(x + 10, y - 17, 60, 33, 9), '#2f9fe8', 235)
    for a in (-60, 20):
        fillp(p, poly((x + a, y - 12), (x + a + 14, y - 12), (x + a + 4, y + 8), (x + a - 5, y + 8)), '#ffffff', 120)


def phones(p, y=-262, x=-8):
    q = QPainterPath(QPointF(x - 118, y))
    q.cubicTo(x - 128, y - 190, x + 128, y - 190, x + 118, y)
    for c, w in ((QColor(255, 250, 244), 28), (INK, 20), (QColor('#ff6fa0'), 9)):
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(c, w, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(q)
    for d in (-1, 1):
        ink(p, rr(x + d * 118 - 20, y - 36, 40, 76, 18), '#ff6fa0', 6)
        fillp(p, rr(x + d * 118 - 9, y - 22, 18, 48, 9), '#ffc2d8')


def tophat(p, x=-6, y=-392, r=0, s=1.0):
    def f():
        ink(p, ell(0, 0, 84, 17), '#26222e')
        ink(p, poly((-52, -4), (-58, -92), (58, -92), (52, -4)), '#26222e')
        fillp(p, poly((-53, -12), (-55, -34), (55, -34), (53, -12)), '#e8415a')
    at(p, x, y, r, s, f)


def spark(p, x, y, r, c='#ffd84d', a=255):
    fillp(p, star(x, y, r, .28, 4), c, a)
# --- лапки: тело без рук (клипы na*), руки ставит сама сценка

import os
from PySide6.QtGui import QImage, QPainter
IM = {}


def img(n):
    if n not in IM:
        IM[n] = QImage(
            os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sprites', n + '.webp')
        ).convertToFormat(QImage.Format_ARGB32_Premultiplied)
    return IM[n]


def put(p, n, x, y):
    """рисует картинку, заранее ужатую ступенями: иначе при мелком размере край получается зубчатым"""
    q = img(n)
    w, h = q.width(), q.height()
    t = p.worldTransform()
    z = max(math.hypot(t.m11(), t.m12()), math.hypot(t.m21(), t.m22())) * p.device().devicePixelRatioF()
    l = 0
    while z < .5 and l < 3:
        z *= 2
        l += 1
    k = (n, l)
    if l and k not in IM:
        IM[k] = q.scaled(max(1, w >> l), max(1, h >> l), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    p.drawImage(QRectF(x, y, w, h), IM[k] if l else q)


def reach(side, x, y):
    """куда дотянется лапка: side -1 слева на экране, 1 справа"""
    sx, sy = side * 48 - 2, -178
    d = math.hypot(x - sx, y - sy)
    k = min(1, 104 / max(d, 1))
    return sx, sy, sx + (x - sx) * k, sy + (y - sy) * k


def limb(side, x, y, out=False):
    """плечо, локоть и кисть. Ручка короткая, как на исходном рисунке; длиннее, только когда надо дотянуться до предмета"""
    sx, sy = side * 40 - 2 + SEAT[0], -164 + SEAT[1]
    dx, dy = x - sx, y - sy
    d = math.hypot(dx, dy) or 1
    m = max(64, min(104, d + 4))
    U = m / 2
    k = min(1, (m - 1) / d)
    x, y = sx + dx * k, sy + dy * k
    d = max(16, d * k)
    a = math.atan2(dy, dx)
    h = math.acos(max(-1, min(1, d / (2 * U))))
    e = [(sx + U * cos(a + q * h), sy + U * sin(a + q * h)) for q in (-1, 1)]
    v = [side * (z[0] - sx) * .5 + (z[1] - sy) for z in e]
    # локоть только наружу
    if out:
        v = [side * z[0] for z in e]
    w = max(0, min(1, .5 + (v[0] - v[1]) / (6 if out else 26)))  # локоть переходит с одной стороны на другую плавно
    return sx, sy, *(e[0][n] * w + e[1][n] * (1 - w) for n in (0, 1)), x, y
SEAT = [0, 0]  # на сколько плечи ниже, когда она сидит
# у клипа есть отдельная голова: рукав рисуется под волосами (слой bm), спереди остаётся только предплечье с лапкой
OVER = [False]


def tex(n):
    from PySide6.QtGui import QBrush
    if ('b', n) not in IM:
        IM[('b', n)] = QBrush(img(n))
    return IM[('b', n)]


def arms(p, l, *A):
    """A: (side, x, y) или (side, x, y, поворот лапки). Рука цельная: рукав из ткани костюма, лапка на его конце"""
    if l not in ('bb', 'bm', 'bf'):
        return
    if l == 'bb':
        HANDS.setdefault(CUR[0], []).extend(A)
    h = '_halo' if l == 'bb' else ''
    M = .3209
    if l == 'bf' and not OVER[0]:
        ts = None
    else:
        ts = torso()
    for a in A:
        side = a[0]
        sx, sy, ex, ey, x, y = limb(*a[:3], out=len(a) > 4)
        n = math.hypot(x - ex, y - ey) or 1
        ux, uy = (x - ex) / n, (y - ey) / n
        wx, wy = x - ux * 12, y - uy * 12
        an = math.degrees(math.atan2(-(x - ex), y - ey))
        fr = front(x, y)
        if l == 'bm' and fr or l == 'bf' and OVER[0] and not fr and not (abs(x + 3) > 88 and y < -178):
            continue
        q = QPainterPath(QPointF(sx, sy))
        q.quadTo(
            sx + (ex - sx) * .55, sy + (ey - sy) * .55, (sx + ex) / 2 + (ex - sx) * .22,
            (sy + ey) / 2 + (ey - sy) * .22
        )
        q.quadTo(ex, ey, ex + (wx - ex) * .34, ey + (wy - ey) * .34)
        q.lineTo(wx, wy)

        def pen(c, w, z=q, cap=Qt.RoundCap):
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(c if not isinstance(c, str) else QColor(c), w, Qt.SolidLine, cap, Qt.RoundJoin))
            p.drawPath(z)
        if l == 'bb':
            pen('#fffaf4', 53)
        elif l == 'bm' or fr or not OVER[0]:
            # рукав растёт из плеча костюма: контур плеча только снаружи туловища, внутри он начинается от подмышки

            if ts:
                p.save()
                w = QPainterPath()
                w.addRect(QRectF(-400, -600, 800, 700))
                p.setClipPath(w.subtracted(ts))
                pen(tex('ink'), 43)
                p.restore()
            L = q.length()
            b = q.percentAtLength(min(L * .5, 9)) if ts else 0
            z = QPainterPath(q.pointAtPercent(b))
            [z.lineTo(q.pointAtPercent(min(1, b + (1 - b) * i / 12))) for i in range(1, 13)]
            if ts:  # внутренняя линия начинается тонко, как росчерк
                for i in range(5):
                    c = q.percentAtLength(min(L * .86, (9 if math.hypot(x - sx, y - sy) > 46 else 30) + 3 * i))
                    z = QPainterPath(q.pointAtPercent(c))
                    [z.lineTo(q.pointAtPercent(min(1, c + (1 - c) * j / 12))) for j in range(1, 13)]
                    pen(tex('ink'), 36.5 + 1.6 * i, z, Qt.FlatCap)
            else:
                pen(tex('ink'), 43, z, Qt.FlatCap)
            # манжета закрыта
            e = QPainterPath(q.pointAtPercent(.985))
            e.lineTo(q.pointAtPercent(1))
            pen(tex('ink'), 43, e)
            pen(tex('fur'), 35)
            p.save()
            p.setClipPath(_wide(z, 35))
            g = QLinearGradient(0, min(sy, ey, wy) - 10, 0, max(sy, ey, wy) + 22)
            g.setColorAt(0, QColor(196, 84, 12, 0))
            g.setColorAt(.35, QColor(196, 84, 12, 0))
            g.setColorAt(1, QColor(196, 84, 12, 80))
            p.fillRect(QRectF(-400, -600, 800, 700), g)
            p.restore()
        r = max(-55, min(55, a[3] if len(a) > 3 else 0)) * .55
        p.save()
        p.translate(x, y)
        p.rotate(an + r)
        p.scale(side * -M, M)
        put(p, 'mitt' + h, -99, -96)
        p.restore()
TORSO = (430, 540), (400, 566), (376, 612), (359, 662), (349, 712), (349, 790)


def torso():
    """силуэт костюма по середине контура, в единицах сцены"""
    if SEAT[1]:
        P = [(x + 5, y + 14) for x, y in TORSO[:4]] + [(334, 684), (317, 716), (305, 760), (316, 800)]
        c = 472
    else:
        P = TORSO
        c = 467
    k = ('torso', SEAT[1])
    if k not in IM:
        q = QPainterPath()
        q.addPolygon(
            QPolygonF(
                [
                    QPointF((x - 470) * .62, (y - 850) * .62) for x,
                    y in P + type(P)((2 * c - x, y) for x, y in P[::-1])
                ]
            )
        )
        q.closeSubpath()
        IM[k] = q
    return IM[k]
# Пряди: нижняя часть волос живёт отдельно от головы, на пружинах. Рука их отталкивает, голова тянет за собой, кончик запаздывает

HANDS = {}
HAIR = {}
CUR = [None]
YL = 86


def _step(fn, t, pose):
    dx, _, ro, *_ = pose
    hx = dx + 2.6 * ro
    o = HAIR.get(fn)
    h = {a[0]: a for a in HANDS.get(fn, ())}
    aim = {}
    for s in (-1, 1):
        a = h.get(s)
        g = (0, 0, 0)
        z = 0
        if a:
            x, y = a[1], a[2]
            # рука впереди: прядь откинута за неё
            if front(x, y):
                z = 1
                g = (7, 13, 13)
            # рука поднята: кончик скользит к груди
            elif y < -178:
                z = 2
                g = (3, -2, -8)
            # рука в сторону под прядью: приподнимает её
            elif abs(x) > 84:
                z = 3
                u = min(1, (abs(x) - 84) / 26)
                g = (3 * u, 8 * u, 6 * u)
        aim[s] = z, [s * g[i] + (1.2, 2.6, 4)[i] * sin(t * 1.7 - .5 * i + s * .6) for i in range(3)]
    if o is None or not 0 <= t - o['t'] < .4:
        HAIR[fn] = dict(
            t=t, hx=hx, z={s: aim[s][0] for s in aim}, x={s: list(aim[s][1]) for s in aim},
            v={s: [0, 0, 0] for s in aim}
        )
        return HAIR[fn]
    dt = t - o['t']
    if dt < 1e-4:
        return o
    hv = max(-160, min(160, (hx - o['hx']) / dt))
    o['t'], o['hx'] = t, hx
    n = max(1, int(dt * 120))
    d = dt / n
    for s in (-1, 1):
        z, g = aim[s]
        X, V = o['x'][s], o['v'][s]
        if z != o['z'][s]:
            # лапка прошла мимо пряди и качнула её
            if z == 1 or o['z'][s] == 1:
                V[1] += s * 60
                V[2] += s * 110
            o['z'][s] = z
        for _ in range(n):
            for i, (w, c, f) in enumerate(((13, .42, .05), (10, .30, .11), (8, .24, .17))):
                q = g[i] - hv * f + (.75 * (X[i - 1] - g[i - 1]) if i else 0)
                V[i] += ((q - X[i]) * w * w - 2 * c * w * V[i]) * d
                X[i] = max(-26, min(26, X[i] + V[i] * d))
    return o


def _bend(X, u):
    # парабола через три узла, умноженная на u*u: у корня нет излома
    a, b, c = X[0] / .16, X[1] / .5184, X[2]
    u = min(u, 1.06)
    return u * u * (a * (u - .72) * (u - 1) / .192 - b * (u - .4) * (u - 1) / .0896 + c * (u - .4) * (u - .72) / .168)


def locks(p, fn, t, q, im, pose=(0, 0, 0), back=None):
    """пряди кадра im в рамке q. back: True откинутые за спину (туловище их закрывает), False лежащие на груди, None все (белая кайма)"""
    o = _step(fn, t, pose)
    sides = [s for s in (-1, 1) if back is None or (o['z'][s] == 1) == back]
    if not sides:
        return
    r = im.width() / q.width()
    YC = -202
    j0 = max(0, round((YC - q.top()) * r))
    H = min(im.height() - j0, round(126 * r))
    M = 30
    W = im.width()
    mid = round((-3 - q.left()) * r)
    m = round(M * r)
    z = QImage((W + 2 * m) * 4, H, QImage.Format_ARGB32_Premultiplied)
    z.fill(0)
    g = QPainter(z)
    # сдвиг строк в четвертях пикселя, иначе край идёт ступеньками
    im = im.copy(0, j0, W, H).scaled(W * 4, H, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    for s in sides:
        x0, w = (0, mid) if s < 0 else (mid, W - mid)
        for j in range(H):
            u = (j / r + YC + 176 - SEAT[1]) / YL
            g.drawImage(round((m + x0 + (_bend(o['x'][s], u) * r if u > 0 else 0)) * 4), j, im, x0 * 4, j, w * 4, 1)
    g.end()
    z = z.scaled(W + 2 * m, H, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    if back:
        g = QPainter(z)
        g.setRenderHint(QPainter.Antialiasing)
        g.setCompositionMode(QPainter.CompositionMode_DestinationOut)
        g.scale(r, r)
        g.translate(-(q.left() - M), -(q.top() + j0 / r))
        g.fillPath(torso(), QColor('black'))
        g.end()
    p.drawImage(QRectF(q.left() - m / r, q.top() + j0 / r, z.width() / r, H / r), z)


def begin(fn):
    CUR[0] = fn
    HANDS[fn] = []
    SEAT[:] = (3, 9) if S.get(fn.__name__, {}).get('clip') == 'navibe' else (0, 0)


def front(x, y):
    return abs(x + 3) < 66 or y < -216 and abs(x + 3) < 86


def _wide(z, w):
    from PySide6.QtGui import QPainterPathStroker
    k = QPainterPathStroker()
    k.setWidth(w)
    k.setCapStyle(Qt.FlatCap)
    k.setJoinStyle(Qt.RoundJoin)
    return k.createStroke(z)


def ease(u):
    u = max(0, min(1, u))
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    u = ease(u)
    return tuple(x + (y - x) * u for x, y in zip(a, b))
# --- кино, музыка, уют

@scene(40, 'sit', (150, 90, 130, 25), 'movie')
def popcorn(p, t, l):
    u = (t % 2.8) / 2.8
    P = mix((38, -140), (24, -196), (u - .22) / .22) if u < .62 else mix((24, -196), (38, -140), (u - .62) / .22)
    if l == 'bf':
        glasses3d(p, -238, -4)
        q = QPainterPath(QPointF(-104, -36))
        q.lineTo(-96, -112)
        q.cubicTo(-40, -124, 40, -124, 100, -112)
        q.lineTo(108, -36)
        q.cubicTo(40, -22, -40, -22, -104, -36)
        ink(p, q, '#5b7fd1', 6)
        for a in (-60, -8, 46):
            line(p, a, -114, a - 3, -32, '#8fabe6', 9)
        line(p, -98, -76, 102, -76, '#8fabe6', 9)
        for i in range(11):
            x = -46 + (i % 6) * 18
            y = -142 - (i // 6) * 12 + 3 * sin(i * 2.1)
            ink(p, ell(x, y, 13, 11), '#fff3c9', 4, False)
        if u > .2 and u < .56:
            ink(p, ell(P[0] - 13, P[1] - 15, 11, 9), '#fff3c9', 4, False)
        arms(p, 'bf', (1, *P, 60))
        b = poly((-62, -138), (56, -138), (42, -46), (-48, -46))
        ink(p, b, '#fff7ee', 6)
        p.save()
        p.setClipPath(b)
        for i in range(-3, 4, 2):
            fillp(p, poly((i * 17 - 11, -142), (i * 17 + 7, -142), (i * 14 + 5, -44), (i * 14 - 10, -44)), '#e8415a')
        p.restore()
        fillp(p, ell(-3, -92, 21), '#fff7ee')
        fillp(p, heart(-3, -93, 10), '#e8415a')


def notes(p, t):
    for i in range(5):
        u = (t * .42 + i / 5) % 1
        d = 1 if i % 2 else -1
        note(
            p, d * (150 + 34 * sin(u * 7 + i)), -170 - 260 * u, 1.05,
            ('#ff6fa0', '#4db6ff', '#ffb02e', '#7ed957', '#b388ff')[i], 255 * fade(u), i % 3 == 0
        )


@scene(
    40, 'nahappy', (130, 120, 130, 20), 'dance',
    lambda t: (7 * sin(t * 6.3 / 2), -abs(sin(t * 6.3 / 2)) * 13, 5 * sin(t * 6.3 / 2), 1, 1)
)


def dance(p, t, l):
    a = sin(t * 3.15)
    l in ('bb', 'bm', 'bf') and arms(p, l, (-1, -118 - 8 * a, -205 - 62 * a), (1, 114 - 8 * a, -205 + 62 * a))
    if l == 'bf':
        phones(p)
    if l == 'wb':
        notes(p, t)
# такт клипа navibe, та же формула в art/arms.py
def beat(u):
    return (.5 + .5 * cos(2 * pi * ((u * 4) % 1 - .12))) ** 1.7


@scene(40, 'navibe', (130, 120, 130, 20), 'music')
def lofi(p, t, l):
    """слушает музыку: сидит и кивает в такт"""
    # иногда одна лапка прихлопывает по коленке
    u = (int(t * 25) % 60) / 60
    n = beat(u)
    a = max(0, sin(t * .7)) ** 3
    arms(p, l, (-1, -62, -84 - 9 * (1 - beat(u + .1)) * (a > .2), 10), (1, 56, -84, -10))
    if l == 'bf':
        at(p, 14, -187 + 6.8 * n, 3.2 * sin(2 * pi * u), 1, lambda: phones(p, -262 + 195, -8 - 9))
    if l == 'wb':
        notes(p, t)
S['dance']['on'] = True


@scene(
    11, 'nahappy', (170, 210, 170, 25), 'any rain',
    lambda t: (6 * sin(t * 2.6), -abs(sin(t * 2.6)) * 9, 3 * sin(t * 2.6), 1, 1)
)


def singing_rain(p, t, l):
    a = min(1, t / 1.0, (11 - t) / .8)
    if l == 'wb':
        for i in range(26):
            u = (t * 1.35 + rnd(i)) % 1
            x = -300 + 600 * rnd(i, 1)
            y = -560 + 590 * u
            if abs(x + 6) < 165 and y > -450:
                continue
            line(p, x, y, x - 5, y + 26, '#6fb7f2', 6, 210 * a)
            if u > .93:
                line(p, x - 12, 8, x - 20, -4, '#6fb7f2', 4, 180 * a)
                line(p, x + 8, 8, x + 16, -4, '#6fb7f2', 4, 180 * a)
        cloud(p, 0, -590 + 30 * (1 - a), 1.75, '#b9c6dc')
    if l == 'bb':
        for c, w in ((QColor(255, 250, 244), 20), (INK, 11)):
            p.setPen(QPen(c, w, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(-122, -150), QPointF(-62, -500))
        q = QPainterPath(QPointF(-232, -424))
        q.cubicTo(-200, -560, 90, -560, 150, -404)
        for x0, x1 in ((150, 55), (55, -40), (-40, -135), (-135, -232)):
            q.quadTo((x0 + x1) / 2, -455, x1, -412 - (x0 - 150) * -.03)
        q.closeSubpath()
        ink(p, q, '#ff6fa0')
        for x in (55, -40, -135):
            line(p, x, -414, -50, -508, '#d94f82', 5)
    if l == 'bf':  # ручка зонта проходит через лапку
        p.setPen(QPen(INK, 11, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(-122, -150), QPointF(-107, -238))
        h = QPainterPath(QPointF(-122, -150))
        h.cubicTo(-126, -128, -100, -122, -98, -142)
        p.setBrush(Qt.NoBrush)
        p.drawPath(h)
    arms(p, l, (-1, -112, -205, 25), (1, 104 + 8 * sin(t * 5.2), -200 - 36 * sin(t * 2.6)))
# --- киношные номера

@scene(
    7.5, 'nawow', (330, 130, 330, 20), 'any film',
    lambda t: (
        0, 0, 34 * max(0, min(1, (t - 1) / .7, (6.2 - t) / .7)), 1,
        1 - .1 * max(0, min(1, (t - 1) / .7, (6.2 - t) / .7))
    )
)


def slowmo(p, t, l):
    """мир замедлился: жёлуди летят мимо, она отклоняется"""
    if l == 'wb':
        a = fade(t / 7.5, .12, .12)
        for i in range(17):
            x = -300 + 37 * i
            f = QFont('monospace')
            f.setPixelSize(27)
            f.setBold(True)
            p.setFont(f)
            for j in range(9):
                u = (t * .22 + rnd(i) + j * .11) % 1
                c = QColor('#46f08a')
                c.setAlpha(int(190 * a * fade(u) * (.4 + .6 * rnd(i, j))))
                p.setPen(c)
                p.drawText(QPointF(x, -500 + 500 * u), 'アカサリスナΛΣΨ01'[int(rnd(i * 9 + j, int(t * 3)) * 11)])
    w = max(0, min(1, (t - 1) / .6, (6.2 - t) / .6))
    arms(
        p, l, (-1, -62 - 72 * w - 14 * w * cos(t * 2.2), -100 - 78 * w - 46 * w * sin(t * 2.2)),
        (1, 60 + 72 * w + 14 * w * cos(t * 2.2 + 1), -100 - 78 * w - 46 * w * sin(t * 2.2 + 1))
    )
    if l == 'wf' and 1.2 < t < 6.4:
        for i, (y, s) in enumerate(((-330, 1.3), (-395, 1.9), (-285, 2.4), (-430, 2.9), (-350, 3.5))):
            u = (t - s) / 2.1
            if 0 < u < 1:
                x = 330 - 660 * u
                for k in range(4):
                    p.setBrush(Qt.NoBrush)
                    p.setPen(QPen(QColor(190, 225, 255, int(170 - k * 40)), 4))
                    p.drawEllipse(QPointF(x + 45 + k * 34, y), 7 + k * 4, 17 + k * 7)
                acorn(p, x, y, .95, 90)


@scene(
    8.5, 'na', (290, 170, 290, 20), 'any film',
    lambda t: (10 * sin(t * 2.3) * (t > 1.4), 0, 5 * sin(t * 2.3) * (t > 1.4), 1, 1)
)


def saber(p, t, l):
    """держит рукоять двумя лапками и размахивает"""
    on = max(0, min(1, (t - .8) / .3, (7.9 - t) / .3))
    w = min(1, max(0, (t - 1.4) / .5))
    s1 = sin(t * 2.3)
    an = (1 - w) * -40 + w * 74 * (abs(s1) ** .6 * (1 if s1 > 0 else -1))
    H = (-6 + 34 * w * s1 - 20 * (1 - w), -128 - 26 * w * abs(s1))
    r = math.radians(an)
    g = lambda k: (H[0] - k * sin(r), H[1] + k * cos(r))

    def blade():
        for q, a in ((44, 45), (32, 80), (22, 200)):
            line(p, 0, -34, 0, -34 - 235 * on, '#35d6ff', q, a * on)
        line(p, 0, -34, 0, -34 - 235 * on, '#ffffff', 11, 255 * on)
    if l == 'wb' and on > .9 and w == 1:  # след от взмаха
        for k in range(1, 7):
            z = sin((t - k * .022) * 2.3)
            b = math.radians(74 * (abs(z) ** .6 * (1 if z > 0 else -1)) - 90)
            line(
                p, H[0] + 90 * cos(b), H[1] + 90 * sin(b), H[0] + 262 * cos(b), H[1] + 262 * sin(b), '#8fe9ff', 20,
                90 - 13 * k
            )
    if l == 'bf':
        at(
            p, *H, an, 1,
            lambda: (
                on > .02 and blade(), ink(p, rr(-10, -36, 20, 72, 6), '#aab4c4', 5),
                fillp(p, rr(-10, -16, 20, 8, 2), '#2b2f3a')
            )
        )
    arms(p, l, (-1, *g(-6)), (1, *g(20)))


@scene(9, 'nahappy', (130, 190, 150, 20), 'any film')
def magic(p, t, l):
    k = ease((t - 2.1) / .4) * (1 - ease((t - 8.3) / .5))
    W = (-98, -150 - 16 * abs(sin(t * 4)) * k)
    H = mix((-112, -262), (-128, -130), (t - 1.5) / .45)
    if l == 'bf' and k > .3:
        at(
            p, W[0] - 8, W[1] + 4, 200 + 12 * sin(t * 8), 1,
            lambda: (
                ink(p, rr(-5, -78, 10, 92, 4), '#26222e', 4), ink(p, rr(-5, -78, 10, 18, 4), '#fffaf4', 4, False)
            )
        )
    arms(p, l, (-1, *(H if t < 2.1 else mix(H, W, k))), (1, *mix((60, -98), (128, -215), (t - 2.2) / .4)))
    if l == 'bf' and t < 1.6:
        tophat(p, y=-392 - 4 * abs(sin(t * 6)))
    if l == 'wf' and t >= 1.6:
        u = min(1, (t - 1.6) / .5)
        x = -6 - 164 * u
        y = -392 + 280 * u - 120 * u * (1 - u)
        at(p, x, y + 12 * u, 180 * u, 1, lambda: tophat(p, 0, 0))
        if t > 2.3:
            for i in range(7):
                v = (t - 2.4 - i * .55) / 1.5
                if 0 < v < 1:
                    X = x + 150 * (rnd(i) - .35) * v
                    Y = y - 60 - 620 * v * (1 - v) - 60 * v
                    k = i % 3
                    if k == 0:
                        acorn(p, X, Y, 1, 260 * v)
                    elif k == 1:
                        ink(p, heart(X, Y, 17), '#ff6fa0', 4)
                    else:
                        ink(p, star(X, Y, 23, a=v * 5), '#ffd84d', 4)
            for i in range(5):
                v = (t * .9 + i / 5) % 1
                spark(p, x - 60 + 120 * rnd(i, int(t * .9 + i / 5)), y - 60 - 110 * v, 15 * fade(v))


@scene(9, 'crouch', (190, 190, 60, 20), 'any film')
def treasure(p, t, l):
    """осторожно меняет золотой жёлудь на мешочек с песком"""
    if l in ('wb', 'wf'):
        X = -205
        if l == 'wb':
            for i in range(10):
                fillp(
                    p, poly((X, -120), (X - 200 + 40 * i, -470), (X - 182 + 40 * i, -470)), '#ffe48a',
                    60 + 30 * sin(t * 3 + i)
                ) if t < 5 else None
        else:
            ink(p, poly((X - 58, 0), (X - 46, -64), (X + 46, -64), (X + 58, 0)), '#a8a294')
            ink(p, rr(X - 56, -82, 112, 22, 5), '#c4beb0')
            if t < 5:
                acorn(p, X, -122 - max(0, t - 4.6) * 80, 1.35)
                spark(p, X + 26 * sin(t * 2), -150 + 10 * cos(t * 3), 11 + 5 * sin(t * 7))
            else:
                ink(p, ell(X, -100, 28, 21), '#c9a877')
                line(p, X - 10, -122, X + 10, -122, INK, 6)
                t > 5.6 and [
                    line(
                        p, X - 40 + 40 * i, -140 - 8 * i % 3, X - 40 + 40 * i + 6 * sin(t * 40 + i), -165, '#e8415a',
                        7
                    ) for i in range(3)
                ]


@scene(8, 'nahappy', (120, 140, 150, 20), 'any film')
def director(p, t, l):
    """в лапках хлопушка: одна держит доску, другая хлопает планкой"""
    u = t % 2.6
    o = 32 * (ease(u / .5) if u < 1.5 else max(0, 1 - (u - 1.5) / .09))
    B = (30, -118)
    r = math.radians(-o)
    tip = (B[0] - 62 + 112 * cos(r) + 6, B[1] - 48 + 112 * sin(r) - 12)
    if l == 'bf':
        q = QPainterPath(QPointF(-94, -378))
        q.cubicTo(-90, -455, 78, -455, 84, -378)
        q.closeSubpath()
        ink(p, ell(-18, -376, 116, 24), '#6a3b52')
        ink(p, q, '#7d4762')
        ink(p, ell(-6, -440, 9), '#6a3b52', 4, False)

        def f():
            ink(p, rr(-68, -44, 136, 88, 7), '#2b2a33')
            [line(p, -50, y, w, y, '#f7f3ee', 5) for y, w in ((-18, 44), (2, 20), (22, 36))]

            def b():
                q = rr(-2, -24, 138, 24, 4)
                ink(p, q, '#2b2a33')
                p.save()
                p.setClipPath(q)
                [
                    fillp(
                        p, poly((i * 32, 0), (i * 32 + 14, -24), (i * 32 + 30, -24), (i * 32 + 16, 0)), '#f7f3ee'
                    ) for i in range(5)
                ]
                p.restore()
            at(p, -66, -46, -o, 1, b)
        at(p, *B, 0, 1, f)
    arms(p, l, (-1, -40, -92, -40), (1, tip[0] + 18, tip[1] - 6))
    if l == 'wf' and 1.58 < u < 1.85:
        [
            line(
                p, 40 + 90 * cos(a), -172 + 50 * sin(a), 40 + 128 * cos(a), -172 + 82 * sin(a), '#ffd84d', 7
            ) for a in (-2.8, -2.2, -.9, -.3)
        ]
# --- просто забавное

@scene(10, 'nahappy', (170, 230, 170, 20), 'any')
def juggle(p, t, l):
    """три жёлудя: лапка ловит, опускается, подбрасывает, и так по очереди"""
    # x: доля своего круга, 0 поймала, h/C бросила
    T, h, C = .9, .32, .6
    hand = lambda side, x: ((side * (112 - 16 * cos(2 * pi * x))), -176 + 24 * sin(2 * pi * x))
    ph = {-1: (t / C) % 1, 1: ((t - T) / C) % 1}
    P = {q: reach(q, *hand(q, ph[q]))[2:] for q in (-1, 1)}
    arms(p, l, (-1, *P[-1], 150), (1, *P[1], -150))
    if l == 'wf':
        for i in range(3):
            c = (t + i * 2 * T / 3) % (2 * T)
            side = -1 if c < T else 1
            c %= T
            if c < h:
                x, y = P[side]
                y -= 24
            else:
                u = (c - h) / (T - h)
                a = reach(side, *hand(side, h / C))[2:]
                b = reach(-side, *hand(-side, 0))[2:]
                x = a[0] + (b[0] - a[0]) * u
                y = a[1] - 24 + (b[1] - a[1]) * u - 4 * 320 * u * (1 - u)
            acorn(p, x, y - 4, .95, t * 260 * (c >= h) + i * 90)


@scene(
    7, 'nahappy', (90, 330, 90, 20), 'any',
    lambda t: (
        0, -230 * max(0, 4 * ((t % 1.75) / 1.1) * (1 - (t % 1.75) / 1.1)),
        360 * min(1, (t % 1.75) / 1.1) * (1 if int(t / 1.75) % 2 else -1), 1,
        1 - .12 * max(0, 1 - abs((t % 1.75) - 1.2) * 9)
    )
)


def flips(p, t, l):
    a = max(0, sin(min(1, (t % 1.75) / 1.1) * pi))
    arms(p, l, (-1, -72 - 50 * a, -92 - 150 * a), (1, 68 + 50 * a, -92 - 150 * a))
    if l == 'wb' and (t % 1.75) > 1.08:
        u = ((t % 1.75) - 1.08) / .6
        if u < 1:
            [
                fillp(
                    p, ell(d * (70 + 90 * u), -12 - 14 * u, 24 * (1 - u) + 6), '#e9dccb', 200 * (1 - u)
                ) for d in (-1, 1)
            ]


@scene(6.5, 'side', (120, 70, 120, 20), 'any', lambda t: (46 * cos(t * 9), 0, 0, 1 if int(t * 9 / pi) % 2 else -1, 1))
def tail_chase(p, t, l):
    if l == 'wb':
        for i in range(4):
            u = (t * 2.3 + i / 4) % 1
            fillp(p, ell((-1) ** i * (90 + 70 * u), -8 - 30 * u, 20 * (1 - u) + 5), '#e9dccb', 190 * (1 - u))


@scene(12, 'nahappy', (110, 90, 110, 20), 'any cold')
def tea(p, t, l):
    """чашка в двух лапках: греется, подносит ко рту, отпивает"""
    u = t % 6
    k = ease((u - 1.6) / .8) * (1 - ease((u - 3.9) / .7))
    X, Y = -7, -118 - 62 * k
    if l == 'bf':
        def cup():
            h = QPainterPath()
            h.addEllipse(QPointF(50, 0), 19, 18)
            for c, w in ((QColor(255, 250, 244), 22), (INK, 15), (QColor('#ff9fbe'), 6)):
                p.setPen(QPen(c, w))
                p.setBrush(Qt.NoBrush)
                p.drawPath(h)
            q = QPainterPath(QPointF(-44, -32))
            q.cubicTo(-46, 40, -20, 38, 0, 38)
            q.cubicTo(20, 38, 46, 40, 44, -32)
            q.closeSubpath()
            ink(p, q, '#ff9fbe')
            ink(p, ell(0, -32, 44, 10), '#a85c2c', 5, False)
            fillp(p, heart(0, 8, 11), '#fff7ee')
        at(p, X, Y, -10 * k, .92, cup)
    arms(p, l, (-1, X - 38, Y + 12, -30), (1, X + 38, Y + 14, 30))
    if l == 'wf' and k < .5:
        for i in range(3):
            v = (t * .35 + i / 3) % 1
            q = QPainterPath(QPointF(X - 18 + 18 * i, Y - 48 - 80 * v))
            q.cubicTo(
                X - 30 + 18 * i, Y - 64 - 80 * v, X - 6 + 18 * i, Y - 76 - 80 * v, X - 18 + 18 * i, Y - 92 - 80 * v
            )
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 255, 255, int(200 * fade(v) * (1 - 2 * k))), 8, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(q)


@scene(9, 'think', (90, 220, 210, 20), 'any')
def daydream(p, t, l):
    if l == 'wf':
        a = min(1, t / .5, (9 - t) / .4)
        for i, r in enumerate((10, 16)):
            t > .25 * i and ink(p, ell(88 + 32 * i, -395 - 30 * i, r * a), '#ffffff', 5)
        if t > .5:
            def f():
                cloud(p, 0, 0, 1.12, '#ffffff')
                k = int(t / 2.2) % 4
                y = 4 * sin(t * 4)
                if k == 0:
                    acorn(p, 0, y - 6, 1.6)
                elif k == 1:
                    ink(p, heart(0, y, 27), '#ff6fa0', 5, False)
                elif k == 2:
                    note(p, -14, y + 18, 1.3, '#4db6ff', 255, True)
                else:
                    ink(p, star(0, y, 38), '#ffd84d', 5, False)
            at(p, 150, -500, 0, a, f)


@scene(9, 'nahappy', (260, 200, 120, 20), 'any love')
def hearts(p, t, l):
    """посылает воздушные поцелуи: лапка ко рту, потом вперёд, и с неё слетает сердечко"""
    u = t % 1.8
    k = ease(u / .45) * (1 - ease((u - .6) / .3))
    P = mix((-122, -196), (-40, -208), k)
    arms(p, l, (-1, *P, 40), (1, 62, -98))
    if l == 'wf':
        for i in range(5):
            v = (t - .85 - i * 1.8) / 2.6
            if 0 < v < 1:
                ink(
                    p, heart(-130 - 100 * v + 20 * sin(v * 9), -205 - 270 * v, 24 * min(1, v * 7) * (1 - .35 * v)),
                    ('#ff6fa0', '#ff9fbe', '#e8415a')[i % 3], 5
                )


@scene(9, 'nahappy', (330, 60, 70, 20), 'any cold winter')
def snowman(p, t, l):
    b = 1 if t < 3 else 0
    arms(
        p, l,
        (
            -1,
            *(
                mix(
                    (-112, -120), (-126, -190), .5 + .5 * sin(t * 9)
                ) if b else mix((-126, -215), (-100, -270), .5 + .5 * sin(t * 9))
            )
        ),
        (
            1,
            *(
                mix(
                    (70, -100), (20, -130), .5 + .5 * sin(t * 9 + 2)
                ) if b else mix((122, -215), (96, -270), .5 + .5 * sin(t * 9))
            )
        )
    )
    if l == 'wf':
        X = -215
        g = lambda s: max(0, min(1, (t - s) / .5))
        [
            ink(p, ell(X, y, r * g(s)), '#f4f9ff') for y, r,
            s in ((-50, 62, .2), (-140, 46, 1.0), (-212, 35, 1.8)) if g(s)
        ]
        if t > 2.4:
            fillp(p, ell(X - 11, -220, 5), '#2b2a33')
            fillp(p, ell(X + 13, -220, 5), '#2b2a33')
            ink(p, poly((X, -212), (X + 40, -204), (X, -200)), '#ff8a2b', 4, False)
            [fillp(p, ell(X, y, 6), '#2b2a33') for y in (-150, -128)]
        if t > 3:
            at(p, X, -244 - 60 * max(0, 3.4 - t), -7, .55, lambda: tophat(p, 0, 0))
    if l in ('wb', 'wf'):
        snow(p, t, l, 9)


def snow(p, t, l, dur):
    a = fade(t / dur, .1, .1)
    for i in range(0 if l == 'wb' else 1, 34, 2):
        u = (t * .22 + rnd(i)) % 1
        fillp(
            p, ell(-320 + 640 * rnd(i, 1) + 22 * sin(t * 1.5 + i), -480 + 480 * u, 5 + 5 * rnd(i, 2)), '#ffffff',
            235 * a * fade(u)
        )
# --- Новый год

def santa(p, x=-6, y=-388):
    q = QPainterPath(QPointF(x - 92, y))
    q.cubicTo(x - 74, y - 92, x + 20, y - 128, x + 112, y - 62)
    q.cubicTo(x + 80, y - 66, x + 78, y - 30, x + 82, y)
    q.closeSubpath()
    ink(p, q, '#e23a4e')
    ink(p, rr(x - 104, y - 17, 200, 35, 17), '#fffaf4')
    ink(p, ell(x + 114, y - 56, 21), '#fffaf4')


@scene(14, 'nahappy', (330, 260, 330, 20), 'any newyear')
def fireworks(p, t, l):
    P = (-118 + 12 * sin(t * 3), -214 - 16 * cos(t * 3))
    if l == 'bf':  # бенгальский огонёк в лапке
        E = (P[0] - 26, P[1] - 92)
        line(p, *P, *E, '#8a8f9c', 6)
        [
            line(p, *E, E[0] + r * cos(a), E[1] + r * sin(a), c, 5, 230) for a, r,
            c in (
                (
                    rnd(i, int(t * 22)) * 6.283, 18 + 34 * rnd(i, int(t * 22) + 7),
                    ('#fff3a0', '#ffd84d', '#ffffff')[i % 3]
                ) for i in range(16)
            )
        ]
        fillp(p, ell(*E, 11), '#ffffff', 240)
    arms(p, l, (-1, *P, 20), (1, 112, -196 - 40 * abs(sin(t * 3))))
    if l == 'bf':
        santa(p)
    if l == 'wb':
        for i in range(12):
            u = t - i * 1.05
            x = -250 + 500 * rnd(i)
            Y = -430 - 190 * rnd(i, 1)
            c = ('#ffd84d', '#ff6fa0', '#4db6ff', '#7ed957', '#b388ff')[i % 5]
            if 0 < u < .5:
                v = u / .5
                line(p, x, -40 + (Y + 40) * v, x, -10 + (Y + 40) * v, c, 7)
            elif .5 <= u < 1.7:
                v = (u - .5) / 1.2
                e = 1 - (1 - v) ** 3
                for k in range(16):
                    r = (130 if k % 2 else 80) * e
                    a = k * pi / 8
                    X, W = x + r * cos(a), Y + r * sin(a) + 70 * v * v
                    line(
                        p, x + r * .82 * cos(a), Y + r * .82 * sin(a) + 62 * v * v, X, W, c, 7 * (1 - v) + 2,
                        255 * (1 - v)
                    )


@scene(11, 'nahappy', (170, 130, 170, 20), 'any newyear')
def gifts(p, t, l):
    """трясёт подарок у уха, пытается угадать, что внутри"""
    k = ease((t - .8) / .5)
    q = t % 3.4
    w = (sin(t * 26) if 1.3 < q < 2.3 else 0) * k
    X, Y = -6 + 7 * w, -128 - 14 * k * (1.3 < q < 2.3)
    r = 7 * w
    if l == 'bf':
        santa(p)

        def box():
            ink(p, rr(-48, -36, 96, 74, 6), '#4db6ff')
            fillp(p, rr(-7, -36, 14, 74, 2), '#ffd84d')
            fillp(p, rr(-48, -6, 96, 13, 2), '#ffd84d')
            [ink(p, ell(z * 15, -45, 15, 10), '#ffd84d', 4) for z in (-1, 1)]
        at(p, X, Y, r, 1, box)
    arms(p, l, (-1, X - 52, Y + 14, -40), (1, X + 52, Y + 14, 40))
    if l == 'wf' and 1.3 < q < 2.6:
        [
            line(
                p, X + d * (72 + 8 * i), Y - 34 + 22 * i, X + d * (90 + 8 * i), Y - 40 + 22 * i, '#ffd84d', 7
            ) for d in (-1, 1) for i in range(3)
        ]


@scene(12, 'nahappy', (330, 90, 330, 20), 'any newyear cold winter')
def frosty(p, t, l):
    arms(p, l, (-1, -124, -186 + 10 * sin(t * 2), 150), (1, 120, -186 - 10 * sin(t * 2), -150))
    if l == 'bf':
        santa(p)
    else:
        l != 'bb' and snow(p, t, l, 12)
# --- состояние компьютера и работа

@scene(9, 'tired', (130, 130, 230, 20), 'hot')
def fan(p, t, l):
    if l == 'wf':
        X, Y = 205, -190
        line(p, X, Y, X, -14, '#fffaf4', 26)
        line(p, X, Y, X, -14, INK, 16)
        ink(p, ell(X, -12, 56, 13), '#8fa3bf')
        ink(p, ell(X, Y, 78), QColor(225, 238, 250, 235))
        [
            fillp(
                p, ell(X + 34 * cos(t * 24 + k * 2.09), Y + 34 * sin(t * 24 + k * 2.09), 31), '#4db6ff', 200
            ) for k in range(3)
        ]
        ink(p, ell(X, Y, 14), '#8fa3bf', 5, False)
        for i in range(4):
            u = (t * .9 + i / 4) % 1
            y = -120 - 60 * i
            line(p, 120 - 80 * u, y, 85 - 80 * u, y + 6 * sin(t * 9 + i), '#bfe6ff', 6, 230 * fade(u))
        for i in range(2):
            u = (t * .7 + i / 2) % 1
            q = ell(-95 + 10 * i, -345 + 150 * u, 9, 14)
            ink(p, q, '#6fc6ff', 4)


@scene(8, 'tired', (190, 60, 60, 20), 'battery')
def lowbatt(p, t, l):
    if l == 'wf':
        X = -165
        ink(p, rr(X - 22, -152, 44, 20, 5), '#8fa3bf')
        ink(p, rr(X - 42, -134, 84, 130, 14), '#fffaf4')
        int(t * 2) % 2 or fillp(p, rr(X - 30, -36, 60, 22, 6), '#e8415a')


@scene(1e9, 'type', (270, 60, 90, 20), 'work', None)
def rack(p, t, l):
    """работа на сервере: рядом стойка с огоньками, на ней каска"""
    if l == 'bf':
        q = QPainterPath(QPointF(-100, -368))
        q.cubicTo(-96, -480, 92, -480, 96, -368)
        q.closeSubpath()
        ink(p, q, '#ffc52e')
        ink(p, rr(-116, -384, 228, 24, 12), '#ffc52e')
        fillp(p, rr(-16, -450, 28, 66, 12), '#ffe08a')
        ink(p, ell(-2, -412, 17), '#fff9dc', 5, False)
    if l == 'wf':
        X = -195
        ink(p, rr(X - 62, -212, 124, 212, 10), '#30343f')
        for i in range(5):
            y = -198 + 39 * i
            fillp(p, rr(X - 50, y, 100, 30, 5), '#474d5c')
            fillp(p, ell(X - 36, y + 15, 6), '#7ed957' if rnd(i, int(t * 7)) > .3 else '#28402a')
            fillp(p, ell(X - 18, y + 15, 6), '#ffb02e' if rnd(i + 9, int(t * 9)) > .5 else '#4a3a20')
            line(p, X + 2, y + 15, X + 38, y + 15, '#262a33', 6)


@scene(1e9, 'sleep', (60, 190, 110, 20), 'sleep')
def zzz(p, t, l):
    if l == 'wf':
        for i in range(3):
            u = (t * .16 + i / 3) % 1
            a = fade(u)
            s = 26 + 36 * u
            x, y = 40 + 95 * u + 12 * sin(u * 8), -400 - 150 * u
            q = poly((x, y), (x + s, y), (x + 3, y + s), (x + s + 3, y + s), close=False)
            for c, w in ((QColor(255, 250, 244, int(255 * a)), 17), (QColor(110, 130, 220, int(255 * a)), 8)):
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(c, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPath(q)


@scene(.5, 'crouch', (90, 40, 10, 40), 'tap')
def tap(p, t, l):
    if l == 'wf' and t > .12:
        u = (t - .12) / .38
        [
            line(
                p, -140 + (26 + 34 * u) * cos(a), -34 + (26 + 34 * u) * sin(a), -140 + (34 + 58 * u) * cos(a),
                -34 + (34 + 58 * u) * sin(a), '#ffd84d', 8, 255 * (1 - u)
            ) for a in [k * pi / 4 for k in range(8)]
        ]


@scene(.62, 'wave', (60, 90, 60, 20), 'tap', lambda t: (0, -46 * max(0, sin(min(1, t / .5) * pi)), 0, 1, 1))
def tapup(p, t, l):
    """кнопка наверху: подпрыгивает и тянется лапкой"""
    if l == 'bf' and t > .2:
        u = min(1, (t - .2) / .4)
        [
            line(
                p, -105 + (24 + 30 * u) * cos(a), -200 + (24 + 30 * u) * sin(a), -105 + (32 + 52 * u) * cos(a),
                -200 + (32 + 52 * u) * sin(a), '#ffd84d', 8, 255 * (1 - u)
            ) for a in [k * pi / 4 for k in range(8)]
        ]


def pillow(p, q=0.0, front=False, up=1.0, sq=0.0):
    """огромная мягкая подушка; q: насколько вмята, up: насколько надута"""
    p.save()
    p.scale(1 + .10 * q + .06 * (1 - up), max(.02, up))
    T = -205 * (1 - .30 * q)
    D = 118 * q
    b = QPainterPath(QPointF(-352, T + 24))
    b.cubicTo(-270, T - 52 * (1 - q * .6) - 78 * sq, -150, T - 8 + D * .25 - 66 * sq, 0, T - 22 + D)
    b.cubicTo(150, T - 8 + D * .25 - 66 * sq, 270, T - 52 * (1 - q * .6) - 78 * sq, 352, T + 24)
    b.cubicTo(322, -130, 322, -70, 358, -6)
    b.cubicTo(230, 12, -230, 12, -358, -6)
    b.cubicTo(-322, -70, -322, -130, -352, T + 24)
    if not front:
        ink(p, b, '#ff9fbe', 7)
        p.save()
        p.setClipPath(b)
        fillp(p, ell(-120, T + 40, 190, 46), '#ffc3d6', 200)
        for i in range(9):
            fillp(p, star(-290 + 72 * i, -58 - 44 * (i % 2), 15, a=i), '#fff3c9', 235)
        p.restore()
        for x, y in ((-352, T + 24), (352, T + 24), (-358, -6), (358, -6)):
            ink(p, ell(x, y, 15), '#fff3c9', 5)
    else:  # передний край, в нём она утопает
        f = QPainterPath(QPointF(-300, T + 52))
        f.cubicTo(-180, T + 40 + D * .4, -120, T + 62 + D * .62, 0, T + 62 + D * .66)
        f.cubicTo(120, T + 62 + D * .62, 180, T + 40 + D * .4, 300, T + 52)
        f.cubicTo(316, -60, 316, -40, 326, -9)
        f.cubicTo(200, 6, -200, 6, -326, -9)
        f.cubicTo(-316, -40, -316, -60, -300, T + 52)
        fillp(p, f, '#ff9fbe')
        p.setBrush(Qt.NoBrush)
        g = QPainterPath(QPointF(-300, T + 52))
        g.cubicTo(-180, T + 40 + D * .4, -120, T + 62 + D * .62, 0, T + 62 + D * .66)
        g.cubicTo(120, T + 62 + D * .62, 180, T + 40 + D * .4, 300, T + 52)
        p.setPen(QPen(QColor('#d9698f'), 6, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(g)
        p.save()
        p.setClipPath(f)
        for i in range(9):
            fillp(p, star(-290 + 72 * i, -58 - 44 * (i % 2), 15, a=i), '#fff3c9', 235)
        p.restore()
    p.restore()


def sink(t):
    # провалилась и подбросило
    if t < .55:
        return min(1, t / .10) * (1 - ease((t - .16) / .32) * 1.25)
    if t < 1.25:
        return 0
    if t < 6.9:
        return .62 + .38 * math.exp(-(t - 1.25) * 3) * cos((t - 1.25) * 11) + .20 * hugk(t) * (.75 + .25 * sin(t * 6.28))
    return .7 * max(0, 1 - (t - 6.9) / .5)


def hugk(t):
    return ease((t - 3.55) / .3) * (1 - ease((t - 6.7) / .3))


def deflate(t):
    return max(0.0, 1 - max(0, t - 7.2) / .6)


def plop(t):
    top = -205 * (1 - .30 * sink(t)) + 118 * sink(t)
    if t < .16:
        return (18, top + 30, 0, 1 + .10 * sin(t * 19), 1 - .16 * sin(t * 19))
    if t < 1.25:  # подлетает, делает сальто и шлёпается животом
        u = (t - .16) / 1.09
        return (18 + 16 * u, -118 - 4 * 270 * u * (1 - u) + 26 * u, -540 * ease(u), 1, 1)
    k = hugk(t)
    w = t - 1.25
    return (
        34 + 7 * k * sin(t * 9.4), (-70 + 34 * sink(t)) * deflate(t) - 46 * math.exp(-w * 4) * abs(sin(w * 6)),
        4 * k * sin(t * 4.7) + 6 * math.exp(-w * 4) * sin(w * 12), 1 + .03 * k, 1 - .05 * k
    )


@scene(7.8, 'lie', (260, 330, 260, 40), 'pillow', plop, seq=((0, 'lie'), (1.25, 'grab', 2.45), (3.6, 'hug')))
def onpillow(p, t, l):
    """плюхается на спину, подлетает с сальто, шлёпается животом, замечает подушку, раскидывает лапки и стискивает её изо всех сил"""
    k = hugk(t)
    sq = k * (.75 + .25 * sin(t * 6.28))
    if l == 'wb':
        p.save()
        p.scale(1 - .07 * sq, 1 + .05 * sq)
        pillow(p, max(-.1, sink(t)), False, deflate(t), sq)
        p.restore()
    on = t > 1.25
    Y = (plop(t)[1]) * 1.0
    h = max(0, min(1, (t - 1.25) / .16)) * deflate(t)
    # тень под ней: вмятина
    if l == 'bb' and on:
        fillp(p, ell(-10, 4, 200, 26), '#d9698f', 120 * h)
    if l == 'wf' and on and h > .02:  # передний край подушки обнимает её снизу: она лежит в подушке, а не на ней
        e = Y - 24 * h - 9 * sq
        q = QPainterPath(QPointF(-262, Y - 10))
        q.cubicTo(-240, e - 34, -205, e - 26, -168, e + 2)
        q.cubicTo(-110, e + 16, -60, e + 9, 0, e + 8)
        q.cubicTo(80, e + 10, 130, e + 12, 176, e - 2)
        q.cubicTo(214, e - 26, 246, e - 30, 268, Y - 10)
        z = QPainterPath(q)
        z.lineTo(300, -16)
        z.lineTo(-292, -16)
        z.closeSubpath()
        g = QLinearGradient(0, e - 20, 0, -10)
        g.setColorAt(0, QColor('#ffb7cf'))
        g.setColorAt(.45, QColor('#ff9fbe'))
        g.setColorAt(1, QColor(255, 159, 190, 255))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawPath(z)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor('#d9698f'), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(q)
        for x, y, d in ((-196, 14, 1), (-120, 30, 1), (128, 26, -1), (198, 12, -1)):
            c = QPainterPath(QPointF(x, e + y))
            c.quadTo(x + 10 * d, e + y + 16, x + 26 * d, e + y + 22)
            p.setPen(QPen(QColor(217, 105, 143, int(170 * h)), 5, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(c)
    if l == 'wf':
        for i in range(16):
            v = (t - (0 if i < 9 else 1.25)) / (2.2 + rnd(i))
            d = (-1) ** i
            if 0 < v < 1:
                at(
                    p, d * (90 + 260 * rnd(i, 1) * (1 - (1 - v) ** 2)) + 24 * sin(t * 3 + i),
                    -190 - 300 * (.5 + rnd(i, 2) * .5) * 4 * v * (1 - v) * .8, 50 * sin(t * 2.4 + i), 1,
                    lambda: ink(p, ell(0, 0, 19, 6.5), '#ffffff', 3, False)
                )
        # «о, подушка!»
        if 1.9 < t < 2.5:
            [
                line(
                    p, -128 + 40 * i, -388 - 12 * (i == 1), -132 + 44 * i, -420 - 16 * (i == 1), '#ffd84d', 8
                ) for i in range(3)
            ]
        u = t - 3.75
        if 0 < u < 1:
            z = 1 - math.exp(-u * 11) * cos(u * 20)
            p.save()
            p.setOpacity(min(1, (1 - u) / .3))
            ink(p, heart(-110, -372 - 60 * u, 30 * z), '#ff4f7d', 6)
            fillp(p, ell(-124, -385 - 60 * u, 7 * z, 4.5 * z), '#ffffff', 220)
            p.restore()
# --- работа с предметами: видно, чем занята

def paper(p, x, y, r=0, s=1.0, c='#fffdf8'):
    def f():
        ink(p, rr(-34, -44, 68, 88, 5), c, 5)
        [line(p, -20, -26 + 16 * i, (18, 8, 20, 2)[i], -26 + 16 * i, '#9fb3cf', 5) for i in range(4)]
    at(p, x, y, r, s, f)


@scene(1e9, 'na', (110, 60, 110, 20), 'work')
def writing(p, t, l):
    """пишет карандашом в блокнот"""
    u = (t * .9) % 1
    row = int(t * .9) % 4
    X = -30 + 42 * u
    Y = -146 + 15 * row + 3 * sin(t * 30)
    if l == 'bf':
        ink(p, rr(-52, -172, 88, 96, 6), '#4db6ff')
        fillp(p, rr(-44, -164, 72, 82, 3), '#fffdf8')
        [line(p, -38, -146 + 15 * i, 20 if i < row else X, -146 + 15 * i, '#7f95b5', 4) for i in range(row + 1)]
    arms(p, l, (-1, -56, -112, -40))
    arms(p, l, (1, X + 30, Y - 20, 20))
    if l == 'bf':
        at(
            p, X, Y, 48, 1,
            lambda: (
                ink(p, rr(-5, -66, 10, 58, 3), '#ffc52e', 4), fillp(p, rr(-5, -66, 10, 9, 2), '#ff6fa0'),
                fillp(p, poly((-5, -9), (5, -9), (0, 0)), '#4a2418')
            )
        )


@scene(1e9, 'na', (130, 80, 130, 20), 'work')
def papers(p, t, l):
    """перебирает бумаги: одну глянула, отбросила, взяла следующую"""
    u = (t * 1.1) % 1
    k = ease((u - .6) / .25)
    if l == 'wf' and t > .6:
        q = ((t * 1.1 - .75) % 1)
        paper(p, 90 + 90 * q, -190 - 90 * q * (1 - q) * 3 + 150 * q * q, 200 * q, .75) if q < .85 else None
    if l == 'bf':
        paper(p, -6, -122, -5, 1.0, '#fff3c9')
        paper(p, -6 + 100 * k, -128 - 50 * k, 4 + 24 * k)
    arms(p, l, (-1, -44, -104, -30), (1, 34 + 84 * k, -112 - 70 * k, 30))


@scene(1e9, 'nahappy', (110, 60, 110, 20), 'work')
def clock(p, t, l):
    """заводит будильник"""
    w = 7 * sin(t * 24) * (t % 2.4 > 1.7)
    X, Y = -7, -128
    if l == 'bf':
        def f():
            [ink(p, ell(d * 30, -44, 17, 14), '#ffc52e', 5) for d in (-1, 1)]
            line(p, -26, 40, -36, 54, INK, 9)
            line(p, 26, 40, 36, 54, INK, 9)
            ink(p, ell(0, 0, 48), '#e8415a')
            ink(p, ell(0, 0, 35), '#fffdf8', 4, False)
            a = t * 5
            line(p, 0, 0, 25 * sin(a), -25 * cos(a), INK, 6)
            line(p, 0, 0, 15 * sin(a / 7), -15 * cos(a / 7), '#e8415a', 7)
        at(p, X, Y, w, 1, f)
    arms(p, l, (-1, X - 50, Y + 14, -40), (1, X + 52, Y - 6 + 12 * sin(t * 9), 40))


@scene(1e9, 'na', (130, 60, 130, 20), 'work')
def globe(p, t, l):
    """крутит глобус: ищет в сети"""
    X, Y = -7, -124
    if l == 'bf':
        ink(p, ell(X, -62, 40, 10), '#b0683a', 5)
        line(p, X, -66, X, -76, INK, 9)
        b = ell(X, Y, 50)
        ink(p, b, '#5cc3ff')
        p.save()
        p.setClipPath(b)
        for i in range(5):
            x = X - 130 + ((t * 95 + i * 62) % 310) - 25
            fillp(p, ell(x, Y - 24 + 23 * (i % 3), 30, 16 + 5 * (i % 2)), '#7ed957')
        p.restore()
        fillp(p, ell(X - 18, Y - 22, 13, 8), '#ffffff', 170)
    arms(p, l, (-1, X - 56, Y + 8, -30), (1, X + 50 - 22 * abs(sin(t * 4)), Y - 14, 30))


@scene(1e9, 'nawow', (150, 250, 150, 20), 'work')
def sky(p, t, l):
    """смотрит на небо из-под лапки"""
    if l == 'wb':
        a = t * .5
        [
            line(
                p, 118 + 62 * cos(a + i * pi / 4), -500 + 62 * sin(a + i * pi / 4), 118 + 84 * cos(a + i * pi / 4),
                -500 + 84 * sin(a + i * pi / 4), '#ffc52e', 10
            ) for i in range(8)
        ]
        ink(p, ell(118, -500, 44), '#ffd84d')
        cloud(p, -70 + 40 * sin(t * .8), -520, .95, '#f2f6fc')
    arms(p, l, (-1, -76, -268, -60), (1, 66, -100))


@scene(1e9, 'nahappy', (200, 150, 110, 20), 'work')
def hammer(p, t, l):
    """стучит игрушечным молотком по зависшей программе"""
    u = (t * 1.5) % 1
    k = ease(u / .55) if u < .55 else 1 - ease((u - .55) / .13)
    P = (-104 - 26 * (1 - k), -128 - 106 * k)
    r = -112 * (1 - k) + 12
    if l == 'wf':
        q = .75 if .66 < u < .8 else 1
        at(
            p, -205, 0, 0, 1,
            lambda: (
                p.scale(2 - q, q), ink(p, rr(-46, -84, 92, 84, 8), '#5b7fd1'),
                fillp(p, rr(-38, -64, 76, 56, 4), '#dfe9ff'),
                [
                    line(
                        p, x - 7, -46, x + 7, -32, '#e8415a', 6
                    ) or line(p, x + 7, -46, x - 7, -32, '#e8415a', 6) for x in (-17, 17)
                ]
            )
        )
        .66 < u < .85 and [
            line(
                p, -205 + 66 * cos(a), -92 + 40 * sin(a), -205 + 96 * cos(a), -92 + 66 * sin(a), '#ffd84d', 8
            ) for a in (-2.7, -2.1, -1, -.4)
        ]
    if l == 'bf':
        at(
            p, *P, r, 1,
            lambda: (ink(p, rr(-6, -84, 12, 98, 4), '#ffc52e', 5), ink(p, rr(-40, -118, 80, 44, 12), '#e8415a'))
        )
    arms(p, l, (-1, *P), (1, 74, -110))


@scene(1e9, 'na', (150, 50, 150, 20), 'work')
def plug(p, t, l):
    """соединяет вилку с розеткой"""
    u = (t * .8) % 1
    g = 50 * (1 - ease(u / .4)) * (u < .4) + 50 * ease((u - .82) / .18)
    Y = -132 + 2 * sin(t * 14) * (u < .4)
    if l == 'bf':
        for d, c in ((-1, '#4db6ff'), (1, '#ff6fa0')):
            q = QPainterPath(QPointF(d * (30 + g / 2) - 7, Y))
            q.cubicTo(d * 100, Y + 10, d * 60, -40, d * 150, -10)
            p.setBrush(Qt.NoBrush)
            [(p.setPen(QPen(k, w, Qt.SolidLine, Qt.RoundCap)), p.drawPath(q)) for k, w in ((INK, 14), (QColor(c), 6))]
        x = -7 - g / 2
        ink(p, rr(x - 44, Y - 18, 42, 36, 9), '#4db6ff', 5)
        [line(p, x - 2, Y + z, x + 12, Y + z, '#8a8f9c', 6) for z in (-8, 8)]
        x = -7 + g / 2
        ink(p, rr(x + 4, Y - 20, 44, 40, 9), '#ff6fa0', 5)
    arms(p, l, (-1, -46 - g / 2, Y + 8, -40), (1, 38 + g / 2, Y + 8, 40))
    if l == 'wf' and .4 < u < .62:
        [spark(p, -7 + 40 * cos(a + t), Y + 40 * sin(a + t), 15) for a in (0, 1.57, 3.14, 4.71)]


@scene(1e9, 'na', (200, 50, 90, 20), 'work')
def doctor(p, t, l):
    """слушает компьютер стетоскопом"""
    b = 1 + .05 * max(0, sin(t * 7))
    X = -170
    P = (-122, -108 - 10 * sin(t * 2))
    if l == 'wf':
        at(
            p, X, 0, 0, b,
            lambda: (
                ink(p, rr(-52, -112, 104, 78, 9), '#30343f'), fillp(p, rr(-42, -102, 84, 58, 4), '#8fd2ff'),
                line(p, 0, -34, 0, -12, INK, 12), ink(p, rr(-32, -14, 64, 13, 5), '#30343f', 5),
                ink(p, heart(0, -74, 15 * b), '#ff4f7d', 4, False)
            )
        )
    if l == 'bf':
        q = QPainterPath(QPointF(-104, -236))
        q.cubicTo(-92, -140, 74, -140, 88, -236)
        q2 = QPainterPath(QPointF(-10, -156))
        q2.cubicTo(-14, -96, -80, -80, *P)
        [
            (
                p.setBrush(Qt.NoBrush), p.setPen(QPen(k, w, Qt.SolidLine, Qt.RoundCap)), p.drawPath(q), p.drawPath(q2)
            ) for k,
            w in ((INK, 12), (QColor('#7ed957'), 5))
        ]
    arms(p, l, (-1, *P), (1, 66, -100))
    if l == 'wf':
        ink(p, ell(P[0] - 14, P[1] - 2, 13), '#c9d3e2', 5)
# --- разговор руками: жесты меняются по ходу рассказа. Каждый жест: (левая лапка, правая лапка) от времени внутри жеста

def _g(*a):
    return a
GEST = [
    lambda t: _g((-1, -106, -152 - 10 * sin(t * 6), -50), (1, 100, -154 - 10 * sin(t * 6 + .5), 50)),                                    # «вот так»: ладошки в стороны
    lambda t: _g((-1, -88, -108), (1, 110, -204 - 8 * abs(sin(t * 7)), 20)),                                                              # «во-первых»: лапка вверх
    lambda t: _g((-1, -40 - 13 * sin(t * 5), -134 - 13 * cos(t * 5), -30), (1, 34 + 13 * sin(t * 5 + pi), -134 - 13 * cos(t * 5 + pi), 30)),  # крутит лапками: «ну, то да сё»
    lambda t: _g((-1, -30 - 76 * ease(t / .9), -128 - 26 * sin(pi * min(1, t / .9)), -40), (1, 24 + 76 * ease(t / .9), -128 - 26 * sin(pi * min(1, t / .9)), 40)),   # «вот такое большое»
    lambda t: _g((-1, -114, -184 + 9 * abs(sin(t * 8)), -30), (1, 84, -108)),                                                             # показывает в сторону
    lambda t: _g((-1, -88, -108), (1, 10 + 6 * sin(t * 9), -136, 60)),                                                                   # лапка к груди: «я»
    lambda t: _g((-1, -114, -200 - 9 * sin(t * 9), -30), (1, 108, -200 + 9 * sin(t * 9), 30)),                                            # обе вверх: «ого»
]


def near(side, x, y, r=0, R=80):
    """жест не дальше, чем достаёт короткая ручка"""
    sx, sy = side * 45 - 3, -167
    d = math.hypot(x - sx, y - sy)
    k = min(1, R / max(d, 1))
    return side, sx + (x - sx) * k, sy + (y - sy) * k, r


def gest(t, step=1.7):
    """плавно переходит от жеста к жесту; порядок каждый раз свой, но без повторов подряд"""
    i = int(t / step)
    u = t - i * step
    o = lambda k: (k * 3 + (k // 7) * 2) % 7
    a, b = GEST[o(i + 1)](u), GEST[o(i)](step + u) if i else ((-1, -88, -108), (1, 84, -108))
    k = ease(u / .32)
    return [near(b[n][0], *mix((b[n] + (0,))[1:4], (a[n] + (0,))[1:4], k)) for n in (0, 1)]


@scene(1e9, 'natalk', (150, 60, 150, 20), 'work talk')
def explain(p, t, l):
    """объясняет и помогает себе руками, как в живом разговоре"""
    arms(p, l, *gest(t))


@scene(1e9, 'nahappy', (150, 60, 150, 20), 'work talk')
def explain2(p, t, l):
    """то же, но радостно: хвастается сделанным"""
    arms(p, l, *gest(t + 5.1, 1.4))


@scene(1e9, 'nashy', (110, 60, 110, 20), 'work talk')
def shy(p, t, l):
    """смущается: сводит и разводит лапки"""
    q = (t * .85) % 1
    g = 15 * (.5 + .5 * cos(q * 2 * pi)) ** .7
    c = t % 4.7 > 3.7
    g = 3 + 2 * abs(sin(t * 11)) if c else g
    y = -132 + 2.5 * sin(t * 2.2)
    X = -4
    w = 5 * sin(t * 1.7)
    arms(p, l, (-1, X - 21 - g, y + 5, -62), (1, X + 21 + g, y + 5, 62))
    if l == 'wf' and c is False and q > .42 and q < .58:
        spark(p, X, y - 24, 9, '#ffb3c9', 200)
# --- полёт: заваливается вперёд, лапки и хвост болтаются, к земле приходит плашмя

FALL = [.5]


def plunge_(t):
    u = min(1, t / max(.12, FALL[0]))
    return (0, 26 * u * u, 3 * sin(t * 26) * (1 - u), 1 - .03 * u, 1 + .04 * u)


@scene(1e9, 'dive', (160, 200, 160, 120), 'work', plunge_)
def plunge(p, t, l):
    """летит: опрокинулась вперёд, лапки навстречу полу"""
    u = min(1, t / max(.12, FALL[0]))
    if l == 'wb' and u > .3:
        [
            line(p, x, -400 - 40 * rnd(i) - 50 * u, x, -400 - 40 * rnd(i) + 50 * u, '#ffffff', 7, 140 * u) for i,
            x in enumerate((-120, -40, 60, 140))
        ]
# --- падение: шлёпнулась, отряхнулась, возмутилась

def puff(p, x, y, s, a):
    fillp(p, ell(x, y, s, s * .8), '#e9e2d6', a)


@scene(1.65, 'splat', (150, 70, 120, 24), 'work')
def splat(p, t, l):
    """шлёпнулась плашмя"""
    if l == 'wf' and t < .75:
        u = t / .75
        [
            puff(
                p, d * (110 + 95 * u + 24 * i), -14 - 26 * u * (i + 1) * .6, 26 * (1 - u) + 7, 210 * (1 - u)
            ) for d in (-1, 1) for i in range(3)
        ]
    if l == 'wf' and t > .2:
        [
            at(
                p, -150 + 62 * cos(t * 4 + i * 2.1), -262 + 15 * sin(t * 4 + i * 2.1), t * 90, 1,
                lambda: ink(p, star(0, 0, 15), '#ffd84d', 4)
            ) for i in range(3)
        ]


@scene(1.9, 'nagrump', (130, 60, 130, 20), 'work')
def dustoff(p, t, l):
    """отряхивается"""
    # смахнула вниз быстро, вернулась мягко
    def pat(q):
        u = q % 1
        g = ease(u / .45) if u < .45 else 1 - ease((u - .45) / .55)
        return g
    a, b = pat(t * 1.7), pat(t * 1.7 + .5)
    arms(p, l, (-1, -40 - 12 * a, -136 + 30 * a, 0, 1), (1, 34 + 12 * b, -136 + 30 * b, 0, 1))
    if l == 'wf':
        [
            puff(
                p, d * (62 + 60 * u) + 6 * i, -70 - 26 * i - 34 * u, 6 + 13 * u, 190 * (1 - u)
            ) for d in (-1, 1) for i in range(3) for u in [(t * 1.7 + i * .37 + (d > 0) * .5) % 1]
        ]


@scene(1e9, 'nagrump', (150, 90, 150, 20), 'work talk')
def scold(p, t, l):
    """возмущается: лапка в бок, другой грозит"""
    c = t % 3.6 > 2.5
    k = ease((t % 3.6 - 2.5) / .2) if c else ease((.2 - t % 3.6) / .2) if t > 3.6 else 0
    h = 3 * sin(t * 10) * k
    arms(
        p, l, near(-1, -92 - h, -120, 40),
        near(1, *mix((110 + 6 * sin(t * 10), -202 + 5 * cos(t * 10), 15 + 18 * sin(t * 10)), (88 + h, -120, -40), k))
    )
    if l == 'wf' and t % 1.8 < 1.1:
        at(
            p, 104, -372, 0, .8 + .25 * abs(sin(t * 6)),
            lambda: [
                (
                    p.setPen(QPen(k, w, Qt.SolidLine, Qt.RoundCap)), p.setBrush(Qt.NoBrush),
                    [p.drawPath(_arc(q)) for q in range(4)]
                ) for k,
                w in ((QColor(255, 250, 244), 15), (QColor('#e8415a'), 7))
            ]
        )


def _arc(q):
    a = q * pi / 2
    c, s = cos(a), sin(a)
    f = lambda x, y: QPointF(x * c - y * s, x * s + y * c)
    z = QPainterPath(f(6, 26))
    z.quadTo(f(7, 7), f(26, 6))
    return z


@scene(3.2, 'tired', (110, 170, 110, 20), 'work')
def dizzy(p, t, l):
    """закружилась голова"""
    if l in ('wb', 'wf'):
        [
            at(
                p, -6 + 104 * cos(a), -418 + 24 * sin(a), t * 120, 1,
                lambda: ink(p, star(0, 0, 17), ('#ffd84d', '#ff9fbe', '#8fd2ff', '#ffd84d')[i], 4)
            ) for i in range(4) for a in [t * 3.4 + i * pi / 2] if (sin(a) < 0) == (l == 'wb')
        ]
