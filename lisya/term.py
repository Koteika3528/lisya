"""Окошко, где видно, какие команды выполняет Лися (Windows)."""
import ctypes, os, sys, time
p = sys.argv[1]
k = ctypes.windll.kernel32
k.OpenProcess.restype = ctypes.c_void_p
h = k.OpenProcess(0x100000, False, os.getppid())
os.system('title Лися работает')
n = 0
# Лися вышла: окошко тоже закрывается
while os.path.exists(p) and k.WaitForSingleObject(ctypes.c_void_p(h), 0) == 258:
    with open(p, 'rb') as f:
        f.seek(n)
        b = f.read()
    if b:
        t = b.decode('utf-8', 'ignore')
        n += len(t.encode('utf-8'))
        sys.stdout.write(t)
        sys.stdout.flush()
    time.sleep(.05)
