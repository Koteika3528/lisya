# Lisya

[Русский](README.ru.md)

Lisya lives on top of your desktop. She walks around, sits on windows and naps, and when asked she opens apps, finds files, changes the volume, looks at the screen and logs in to servers over SSH. She thinks with whatever model you connect.

![Lisya asks before deleting a file](docs/confirm.png)

She speaks Russian and English. Most comments in the code and the instructions for the model are in Russian.

## Requirements

- Windows 10, or Linux with GNOME 48–51 (Wayland).
- Python 3.13 or newer.
- A model with tool support and a context of 16 thousand tokens or more. Any server with the OpenAI API will do: Ollama, llama.cpp or a cloud one.

She also starts without a model. Short requests work on their own: "open notepad", "quieter", "remind me in 10 minutes", "weather in Prague". For anything else she says that no model is connected and offers to connect one.

## Running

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

`gnome/install.sh` adds a small GNOME extension. Lisya works without it, but sees windows less well, and the system asks for permission every time she takes a screenshot. Log out and back in after installing it.

## Connecting a model

Right-click Lisya and choose "Connect a model…". You need an address, a model name, and a key if the server wants one. "Test and save" asks the model one question and keeps the settings only if it answers.

![The model window](docs/model.png)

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

## What has been tested

On 28 December 2026, from a clean copy of this folder:

- **Ubuntu 26.04, GNOME 50:** starting without a model, connecting one, storing the key, opening and closing apps, the list of windows, a screenshot, the question before deleting. The model was a stub, so this tested the program and not the thinking.
- **Windows 10 in a virtual machine:** the same with a real model, Qwen3.5-2B in llama.cpp on the CPU. The first answer took about five minutes, the next ones 10–25 seconds. A model of this size handles simple things and gets lost in long ones.
- **Qwen4-35B-A3B in llama.cpp:** only the conversation and the choice of tools, without a real desktop.

Not tested: Windows 11, desktops other than GNOME, cloud servers, Ollama, and a fresh install with the commands above (the libraries were already there).

## License

The code is under [MIT](LICENSE). The pictures are not: [all rights reserved](LICENSE-ART.md). They were made with a neural network. Third-party libraries are listed in [THIRD_PARTY.md](THIRD_PARTY.md) and are not included in this repository.

Written with the help of Claude. Author: Kotik, Telegram [@kotik3528](https://t.me/kotik3528).
