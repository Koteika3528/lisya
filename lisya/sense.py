"""Что сейчас происходит на компьютере: печатают, смотрят кино, играют, слушают музыку или отошли.
Всё остаётся на этом компьютере, никуда не отправляется и не записывается."""
import re, sys, threading, time
VIDEO = re.compile(
    r'chrom|firefox|brave|edge|opera|vivaldi|vlc|mpv|totem|showtime|celluloid|haruna|smplayer|kodi', re.I
)
MUSIC = re.compile(r'spotify|rhythmbox|amberol|lollypop|music|audacious|clementine|strawberry|elisa', re.I)
BROWSER = re.compile(r'chrom|firefox|brave|msedge|opera|vivaldi', re.I)


class Sense(threading.Thread):
    def __init__(s, osapi):
        super().__init__(daemon=True)
        s.os = osapi
        s.idle = 0.0
        s.win = None
        s.ptr = None
        s.mon = None
        s.media = ''
        s.cpu = 0
        s.bat = None
        s.ptr_t = 0.0
        s.key_t = 0.0
        s.ok = False
        s.fast = False
        s.start()

    def run(s):
        n = 0
        while True:
            try:
                s.look(n)
            except Exception:
                pass
            n += 1
            for _ in range(28):  # пока она на окне, следим за ним чаще
                time.sleep(.018)
                if s.fast:
                    s.win_only()

    def win_only(s):
        q = s.os.sense(False).get('state')
        if q:
            s.mon, s.win = q['m'], q['w']

    def look(s, n):
        import psutil
        q = s.os.sense(n % 6 == 0)
        t = time.monotonic()
        s.idle = q.get('idle', s.idle)
        w = q.get('state')
        s.ok = bool(w)
        if w:
            s.mon = w['m']
            s.win = w['w']
            p = tuple(w['p'])
            if p != s.ptr:
                s.ptr = p
                s.ptr_t = t
        # активность есть, а указатель стоит: печатают
        if s.idle < .7 and t - s.ptr_t > 1.2 and s.ok:
            s.key_t = t
        if 'media' in q:
            m = [x for x in q['media'] if x[1] == 'Playing']
            s.media = ''
            for name, _, title, url in m:
                s.media = 'music' if MUSIC.search(name) or 'music.' in url else 'video' if VIDEO.search(name) else 'music'
        if n % 10 == 0:
            s.cpu = s.cpu * .6 + psutil.cpu_percent() * .4
            b = psutil.sensors_battery()
            s.bat = b.percent if b and not b.power_plugged else None

    @property
    def typing(s):
        return time.monotonic() - s.key_t < 6

    def mode(s):
        w = s.win or {}
        if w.get('full'):
            return 'movie' if s.media == 'video' or BROWSER.search(w.get('cls', '')) or VIDEO.search(w.get('cls', '')) else 'game'
        if s.typing:
            return 'typing'
        if s.media:
            return 'movie' if s.media == 'video' else 'music'
        return 'away' if s.idle > 60 else 'free' if s.idle > 15 else 'work'
    # доли экрана: масштаб у оконной системы и у Qt может быть разный

    def frac(s, x, y):
        m = s.mon
        return ((x - m[0]) / m[2], (y - m[1]) / m[3]) if m else None
