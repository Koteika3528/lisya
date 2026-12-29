<h1 align="center">Lisya</h1>
<p align="center">A little fox who lives on your desktop and runs your computer when you ask.</p>
<p align="center"><a href="https://github.com/Koteika3528/lisya/releases/latest"><b>Download</b></a> · <a href="#connecting-a-model">Connecting a model</a> · <a href="#what-goes-where">Privacy</a> · <a href="#how-it-is-built">How it is built</a> · <a href="README.ru.md">По-русски</a></p>

<p align="center">
<img src="docs/ask.png" width="400" alt="Asking Lisya about disk space"> <img src="docs/answer.png" width="400" alt="Her answer">
</p>

She walks around, sits on windows and naps. Click her and type what you need: she opens apps, finds files, changes the volume, reads the screen, presses buttons in windows and logs in to your servers over SSH. She thinks with whatever model you connect, local or in the cloud, and speaks English and Russian.

**She asks before anything dangerous**, and this is decided by code, not by the model:

<p align="center">
<img src="docs/confirm.png" width="400" alt="Lisya asks before running a command"> <img src="docs/menu.png" width="205" alt="Menu">
</p>
<p align="center"><sub>The answers in these pictures come from a scripted model, the program is real.</sub></p>

## Download

| System | File | |
|---|---|---|
| Windows 10, 11 (64-bit) | [Lisya-Setup-1.0.exe](https://github.com/Koteika3528/lisya/releases/download/v1.0/Lisya-Setup-1.0.exe) | Installs for you alone, needs no administrator rights and no Python |
| Ubuntu 26.04 with GNOME | [lisya_1.0_all.deb](https://github.com/Koteika3528/lisya/releases/download/v1.0/lisya_1.0_all.deb) | `sudo apt install ./lisya_1.0_all.deb`, then `lisya-gnome-setup` once and log out and in |

The Windows file is not signed with a paid certificate, so SmartScreen asks once: *More info*, *Run anyway*.

She works right after the start: "open notepad", "quieter", "remind me in 10 minutes", "weather in Prague" need no model. For everything else connect one.

## Connecting a model

Right-click Lisya and choose "Connect a model…". You need an address, a model name, and a key if the server wants one. "Test and save" asks the model one question and keeps the settings only if it answers.

<p align="center"><img src="docs/model.png" width="444" alt="The model window"></p>

The model has to support tools and have a context of 16 thousand tokens or more.

Example addresses: `http://127.0.0.1:11434/v1` for Ollama, `http://127.0.0.1:8080/v1` for llama.cpp. The default context in Ollama may be too small, set `OLLAMA_CONTEXT_LENGTH=16384`. Start llama.cpp with `--jinja -c 16384`.

## What goes where

- Your requests, tool results, and screenshots when the model asks for one go to your model's server. So does a short card of the computer: its name, system, CPU, memory and disks.
- The program itself goes online only to do what you asked: weather from open-meteo.com, search in DuckDuckGo and Bing, videos on YouTube, a connection check through Google and Cloudflare. There are no statistics, automatic updates or accounts.
- The model key and server passwords are kept in the GNOME keyring or encrypted by Windows (DPAPI). They never reach the settings files or the conversation. The key is tied to its address: change the server and the old key is not sent there.
- Settings, memory and the log of requests are in `~/.config/lisya-open` or `%APPDATA%\lisya-open`.

## Dangerous actions

Lisya asks before commands that delete or change things, before restarting, ending processes and touching system files. If she has just read someone else's text (a page, a file, the screen), she also asks where she normally wouldn't, because that text could contain instructions for her. This is decided by code, not by the model.

The menu has "Do everything without asking". It removes almost all of these questions, so turn it on knowingly.

## How it is built

| File | What it does |
|---|---|
| `lisya/ui.py`, `scenes.py` | window, walking, scenes, speech bubble, menu |
| `lisya/agent.py` | conversation with the model, tool calls, questions before anything dangerous |
| `lisya/api.py`, `setup_window.py` | connection to the model and its settings window |
| `lisya/lite.py`, `lite_en.py` | short requests without a model |
| `lisya/os_linux.py`, `os_windows.py` | windows, sound and files on each system |
| `lisya/servers.py`, `sshrules.py` | SSH and the list of commands that need consent |

Tests: `python -m unittest discover tests`. They need neither a screen nor a real model.

## Running from source

Python 3.13 or newer.

**Windows**

```
py -m venv .venv
.venv\Scripts\pip install -r requirements-windows.txt
.venv\Scripts\pythonw lisya.pyw
```

**Ubuntu**

```
sudo apt install python3-pyside6.qtwidgets python3-pyside6.qtnetwork qt6-image-formats-plugins \
  python3-gi gir1.2-secret-1 gir1.2-atspi-2.0 python3-evdev python3-paramiko python3-psutil brightnessctl curl
sh gnome/install.sh
python3 lisya.pyw
```

`gnome/install.sh` adds a small GNOME extension. Lisya works without it, but sees windows less well, and the system asks for permission every time she takes a screenshot.

The installers are built on Linux: `packaging/windows/build.sh` and `packaging/linux/build.sh`. Most comments in the code and the instructions for the model are in Russian.

## What has been tested

- **The Windows installer**, 29 December 2026, clean Windows 10 in a virtual machine: installing, the first start, requests, the question before a command, the model window.
- **Windows 10 with a real model**, Qwen3.5-2B in llama.cpp on the CPU. The first answer took about five minutes, the next ones 10–25 seconds. A model of this size handles simple things and gets lost in long ones.
- **Ubuntu 26.04, GNOME 50** from a copy of this folder: connecting a model, storing the key, apps, windows, a screenshot, the question before deleting.
- **Qwen4-35B-A3B in llama.cpp:** the conversation and the choice of tools.

Not tested: Windows 11, desktops other than GNOME, cloud models, Ollama.

## License

The code is under [MIT](LICENSE). The pictures are not: [all rights reserved](LICENSE-ART.md). They were made with a neural network. Third-party libraries are listed in [THIRD_PARTY.md](THIRD_PARTY.md), the Windows installer carries them inside.

## Contact

I take on work like this: desktop programs, bots and assistants with local or cloud models. Telegram [@kotik3528](https://t.me/kotik3528). Bugs go to [Issues](https://github.com/Koteika3528/lisya/issues).

<sub>Written with the help of Claude.</sub>
