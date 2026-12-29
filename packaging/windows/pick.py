"""Копирует из полного набора библиотек только то, что нужно Лисе: pick.py <откуда> <куда>"""
import os, re, shutil, sys
a, b = sys.argv[1:3]; n = 0
QT = re.compile(r'(Qt6(Core|Gui|Widgets|Network|Svg)\.dll|Qt(Core|Gui|Widgets|Network)\.pyd|pyside6\.abi3\.dll|__init__\.py|_config\.py|_git_pyside_version\.py|(msvcp|vcruntime|concrt).*\.dll|qt\.conf|plugins/(platforms|styles|imageformats|iconengines)/.*\.dll)$', re.I)
for d, ds, fs in os.walk(a):
    ds[:] = [x for x in ds if x not in ('__pycache__', 'tests', 'test')]
    for f in fs:
        p = os.path.join(d, f); r = os.path.relpath(p, a).replace(os.sep, '/')
        if f.endswith(('.pyi', '.exe', '.lib', '.h')) or r.startswith('bin/') or r.startswith('PySide6/') and not QT.fullmatch(r[8:]): continue
        t = os.path.join(b, r); os.makedirs(os.path.dirname(t), exist_ok=True); shutil.copyfile(p, t); n += os.path.getsize(p)
print(f'библиотеки: {n / 1e6:.0f} МБ')
