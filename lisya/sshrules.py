"""Какие команды безвредны, а о каких спросить. Правила перенесены из ИИ-администратора (local-ai/src/ai_ssh.py)."""
import re, shlex
W = r'[\w@.:,+/=%\-]+'
TIME = r'@?[\w :.+\-]{1,40}'


def flags(a, solo, val={}):
    """Все ли аргументы из белого списка: solo — флаг без значения, val — флаг -> как выглядит значение. Возвращает остальное или None."""
    rest = []
    i = 0
    while i < len(a):
        x = a[i]
        k, eq, v = x.partition('=')
        if x.startswith('--') and eq and k in val:
            if not re.fullmatch(val[k], v):
                return None
        elif x in val:
            i += 1
            if i >= len(a) or not re.fullmatch(val[x], a[i]):
                return None
        elif re.fullmatch(solo, x):
            pass
        elif x.startswith('-'):
            m = next((f for f in val if len(f) == 2 and x.startswith(f) and re.fullmatch(val[f], x[2:])), None)
            if not m:
                return None
        else:
            rest.append(x)
        i += 1
    return rest
SECRET = re.compile(r'shadow|secret|passw|token|credential|\.key|\.pem|\.env|\.ssh|id_[a-z]|htpasswd|/auth/', re.I)


def logs(ps):
    return all(
        ('..' not in p) and not SECRET.search(p) and (
            p.startswith('/var/log/') or p in (
                '/etc/os-release', '/etc/hostname', '/etc/hosts', '/etc/resolv.conf', '/proc/loadavg',
                '/proc/meminfo', '/proc/cpuinfo', '/proc/uptime', '/proc/mdstat'
            )
        ) for p in ps
    )


def absolute(ps):
    return all(p.startswith('/') and '..' not in p for p in ps)


def none(a):
    return not a


def one(a, first):
    if not a:
        return False
    c, a = a[0], a[1:]
    if c in ('uptime', 'whoami', 'w', 'who', 'nproc', 'arch', 'hostname'):
        return none(a) or a == ['-p'] and c == 'uptime'
    if c == 'id':
        return none(a)
    if c == 'date':
        return none(a) or a == ['-u']
    if c == 'uname':
        return flags(a, r'-[asrvmo]+') == []
    if c == 'df':
        r = flags(a, r'-[hTiklP]+')
        return r is not None and absolute(r)
    if c == 'free':
        return flags(a, r'-[hmgbkwt]+') == []
    if c == 'lsblk':
        return flags(a, r'-[fpam]+') == []
    if c == 'lscpu':
        return none(a)
    if c == 'last':
        return flags(a, r'-[xaFw]+|-\d+', {'-n': r'\d+'}) == []
    if c == 'ss':
        return flags(a, r'-[tulnpaesmoxiH46]+') == []
    if c == 'ps':
        return a in (
            ['aux'], ['auxf'], ['-ef'], ['aux', '--sort=-%mem'], ['aux', '--sort=-%cpu'], ['aux', '--sort', '-%mem'],
            ['aux', '--sort', '-%cpu']
        )
    if c == 'lsof':
        return any(x.startswith('-i') for x in a) and all(
            re.fullmatch(r'-[nP]+|-i[46]?(tcp|udp|TCP|UDP)?(:\d+)?|:\d+|-sTCP:LISTEN', x) for x in a
        )
    if c == 'netstat':
        return flags(a, r'-[tulnpaers46]+') == []
    if c == 'ip':
        return bool(a) and all(
            x in ('a', 'addr', 'address', 'r', 'route', 'link', 'neigh', 'show', '-br', '-4', '-6', '-s') for x in a
        )
    if c == 'ls':
        r = flags(a, r'-[lahtrSRd1i]+')
        return r is not None and absolute(r)
    if c == 'du':
        r = flags(a, r'-[shxkmac]+|-d\d', {'--max-depth': r'\d'})
        return bool(r) and absolute(r)
    if c == 'dmesg':
        return flags(a, r'-T|-H|-P', {'--level': r'[a-z,]+', '-l': r'[a-z,]+'}) == []
    if c == 'apt':
        return a == ['list', '--upgradable']
    if c == 'docker':
        return bool(a) and (
            a[0] in ('ps', 'images', 'version') and flags(a[1:], r'-a|-q') == [] or a[0] == 'logs' and flags(
                a[1:], r'-t', {'--tail': r'\d+', '-n': r'\d+', '--since': TIME}
            ) not in (None, []) or a == ['stats', '--no-stream']
        )
    if c == 'systemctl':
        if a == ['--failed'] or a == ['--failed', '--no-pager'] or a == ['--no-pager', '--failed']:
            return True
        r = flags(
            a, r'--no-pager|--all|-a|-l|--full|--failed|--no-legend',
            {'-n': r'\d+', '--lines': r'\d+', '--type': r'[a-z,]+', '--state': r'[a-z,]+', '-t': r'[a-z,]+'}
        )
        return bool(r) and r[0] in (
            'status', 'is-active', 'is-enabled', 'is-failed', 'list-units', 'list-timers', 'list-unit-files'
        ) and all(re.fullmatch(r'[\w@.:\-]+', x) for x in r)
    if c == 'journalctl':
        return flags(
            a, r'--no-pager|-[bkxerq]+|--disk-usage|--list-boots|-b-?\d+',
            {
                '-u': r'[\w@.:\-]+', '--unit': r'[\w@.:\-]+', '-n': r'\d+', '--lines': r'\d+', '-p': r'[\w.]+',
                '--priority': r'[\w.]+', '--since': TIME, '--until': TIME, '-S': TIME, '-U': TIME, '-o': r'[a-z\-]+',
                '-g': r'[^\n]{1,200}', '--grep': r'[^\n]{1,200}', '-t': r'[\w.\-]+'
            }
        ) == []
    if c in ('head', 'tail'):
        r = flags(a, r'-\d+', {'-n': r'\d+', '-c': r'\d+'})
        return r is not None and (logs(r) and bool(r) if first else r == [])
    if c == 'cat':
        return bool(a) and first and logs(a)
    if c == 'wc':
        r = flags(a, r'-[lwc]+')
        return r is not None and (bool(r) and logs(r) if first else r == [])
    if c in ('grep', 'egrep', 'zgrep'):
        r = flags(
            a, r'-[iEvcnowFhH]+|--color=never',
            {'-A': r'\d+', '-B': r'\d+', '-C': r'\d+', '-m': r'\d+', '-e': r'[^\n]{1,300}'}
        )
        if r is None:
            return False
        f = r if '-e' in a else r[1:]
        return (bool(r) or '-e' in a) and (bool(f) and logs(f) if first else f == [])
    if c == 'sort' and not first:
        return flags(a, r'-[nrhuV]+', {'-k': r'[\d,.nrh]+'}) == []
    if c == 'nginx':
        return a in (['-t'], ['-v'], ['-V'])
    if c == 'curl' and first:
        r = flags(
            a, r'-[sSIikLv]+|--head|--silent|--insecure',
            {'-m': r'\d{1,3}', '--max-time': r'\d{1,3}', '-o': r'/dev/null', '-w': r'[%\w:,. ]{1,60}'}
        )
        return bool(r) and len(r) == 1 and bool(
            re.fullmatch(r'(https?://)?(127\.0\.0\.1|localhost)(:\d{1,5})?/?', r[0])
        )
    if c == 'uniq' and not first:
        return flags(a, r'-[cdu]+') == []
    if c == 'cut' and not first:
        return flags(a, r'', {'-c': r'[\d,\-]+', '-f': r'[\d,\-]+', '-d': r'[^\n]'}) == []
    return False


def hard(cmd):
    """Опасное: спрашиваем всегда. Обычные изменения по просьбе владельца идут сразу."""
    return bool(re.search(r'\brm\b[^;|&]*\s(-\w*[rRf]|--rec|--force|/)|\b(shred|mkfs|wipefs|fdisk|parted|lvremove|mdadm|userdel|usermod|passwd|chpasswd|visudo|groupdel|crontab\s+-r|eval|unlink|truncate)\b|\bdd\b.*of=|\bfind\b.*(-delete|-exec)|'
        r'\b(shutdown|reboot|poweroff|halt|init\s+[06])\b|systemctl\b.*\b(stop|disable|mask|isolate|kexec)\b|\b(restart|reload|stop|kill\w*)\b.*\b(ssh|sshd|network\w*|systemd-networkd|x-ui|xray)\b|docker\b.*\b(rm|rmi|down|prune|kill)\b|'
        r'\b(nft|iptables|ip6tables|ufw|firewall-cmd|netplan)\b|\bip\s+(link|route|addr\w*)\s+(del|set|flush|add|replace)|authorized_keys|/etc/(sudoers|shadow|passwd|fstab|ssh|pam)|/boot|\b(drop|delete|truncate)\s+(table|database|from)\b|'
        r'\b(remove|purge|autoremove|full-upgrade|dist-upgrade)\b|\|\s*(sudo\s+)?(ba|z|da)?sh\b|base64\s+(-d|--decode)|git\s+(reset\s+--hard|clean)|\b(python\d?|perl|ruby|node|php)\s+-[ce]\b|chmod\s+-R|chown\s+-R', cmd, re.I | re.S))


def readonly(cmd):
    # спрятать ошибки или показать их вместе с выводом: ничего не меняет
    cmd = re.sub(r'(?<=\S)\s+2>\s?(/dev/null|&1)(?=\s|$|[;|&])', '', cmd)
    if len(cmd) > 1000 or re.search(r'[\n\r\x00$`\\<>(){}!#~*?\[\]]', cmd):
        return False
    try:
        x = shlex.shlex(cmd, posix=True, punctuation_chars=';|&')
        x.whitespace_split = True
        x.commenters = ''
        toks = list(x)
    except ValueError:
        return False
    first = True
    cur = []
    seq = []
    for t in toks:
        if re.fullmatch(r'[;|&]+', t):
            if t not in ('|', '&&', ';', '||'):
                return False
            seq.append((cur, first))
            cur = []
            first = t != '|'
        else:
            cur.append(t)
    if cur or not seq or (toks and toks[-1] != ';'):
        seq.append((cur, first))
    for a, f in seq:
        if a[:2] == ['sudo', '-n']:
            a = a[2:]
        elif a[:1] == ['sudo']:
            a = a[1:]
        if not one(a, f):
            return False
    return True
