# Third-party libraries / Чужие библиотеки

The repository does not contain them. The Windows installer does: unchanged packages from PyPI and Python itself from python.org, the texts of their licences are installed next to them in `lib/*.dist-info`. Qt is used as separate DLL files that can be replaced. The .deb uses the libraries of the system.
В репозитории их нет. Установщик для Windows несёт их с собой: пакеты с PyPI без изменений и Python с python.org, тексты лицензий лежат рядом с ними в `lib/*.dist-info`. Qt подключён отдельными DLL, их можно заменить. Пакет .deb берёт библиотеки системы.

| Library | Version | Licence |
|---|---|---|
| Python | 3.13 | PSF-2.0 |
| Qt for Python (PySide6, shiboken6) | 6.12.1 | LGPL-3.0 or GPL |
| paramiko | 5.1.0 | LGPL-2.1 |
| cryptography | 51.0.1 | Apache-2.0 or BSD-3-Clause |
| bcrypt | 5.1.0 | Apache-2.0 |
| PyNaCl | 1.6.2 | Apache-2.0 |
| psutil | 7.2.2 | BSD-3-Clause |
| invoke | 3.0.3 | BSD-2-Clause |
| cffi | 2.1.1 | MIT-0 |
| pycparser | 3.12 | BSD-3-Clause |
| mss | 10.2.0 | MIT |
| comtypes | 1.5.1 | MIT |
| pycaw | 20260927 | MIT |
| winrt packages | 4.x | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |

On Linux also: PyGObject, python-evdev, libsecret, AT-SPI from the distribution, each under its own licence.

The font is whatever the system has (Inter or Segoe UI), no font files are included.
