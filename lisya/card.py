"""Карточка этого компьютера: что за машина и что о ней известно. Попадает в описание системы, которое читает модель."""
import os, platform, socket
from . import common


def pc():
    return common.load('pc.json', {})


def describe(osname):
    import psutil, shutil, subprocess
    c = pc()
    d = {
        'name': socket.gethostname(), 'os': osname, 'ram': f'{psutil.virtual_memory().total / 2 ** 30:.0f} ГБ',
        'disks': []
    }
    nt = os.name == 'nt'
    try:
        if nt:
            import winreg
            d['cpu'] = winreg.QueryValueEx(
                winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'HARDWARE\DESCRIPTION\System\CentralProcessor\0'),
                'ProcessorNameString'
            )[0].strip()
        else:
            d['cpu'] = next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name'))
    except Exception:
        d['cpu'] = platform.processor()
    try:
        if shutil.which('nvidia-smi'):
            d['gpu'] = subprocess.run(
                ['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True,
                text=True, timeout=8, creationflags=0x08000000 if nt else 0
            ).stdout.strip().replace('\n', '; ')
        elif nt:
            d['gpu'] = subprocess.run(
                [
                    'powershell', '-NoProfile', '-Command',
                    '[Console]::OutputEncoding=[Text.Encoding]::UTF8;(Get-CimInstance Win32_VideoController).Name'
                ],
                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=20,
                creationflags=0x08000000
            ).stdout.strip().replace('\n', '; ')
    except Exception:
        pass
    for p in psutil.disk_partitions():
        try:
            if ('fixed' in p.opts) if nt else p.mountpoint in ('/', '/home'):
                d['disks'].append(f'{p.mountpoint} {psutil.disk_usage(p.mountpoint).total / 2 ** 30:.0f} ГБ')
        except OSError:
            pass
    if any(c.get(k) != v for k, v in d.items()):
        c.update(d)
        common.save('pc.json', c)
    return c


def line(c):
    return f'{c.get("name", "?")}: {c.get("os", "")}, {c.get("cpu", "")}, память {c.get("ram", "")}' + (f', видеокарта {c["gpu"]}' if c.get('gpu') else '') + (
        ', диски ' + ', '.join(c['disks']) if c.get('disks') else ''
    ) + ''.join('\n  - ' + n for n in c.get('notes', []))


def pc_note(fact, old=''):
    c = pc()
    q = old.lower().strip()
    L = [x for x in c.get('notes', []) if x != fact and not (q and q in x.lower())]
    c['notes'] = (L + ([fact.strip()[:240]] if fact.strip() else []))[-20:]
    common.save('pc.json', c)
