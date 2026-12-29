"""Запуск Лиси: python lisya.pyw. На Windows двойной щелчок откроет её без окна консоли."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.stderr is None:  # pythonw: писать некуда, а библиотеки пробуют
    sys.stdout = sys.stderr = open(os.devnull, 'w')
from lisya.ui import main
main()
