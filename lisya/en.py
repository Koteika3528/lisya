"""Язык. Все надписи в программе написаны по-русски, здесь их английские пары: tr() подставляет перевод в последний миг, перед показом.
Инструменты отвечают модели по-русски, отвечает хозяину она сама на его языке."""
import os, re
CUR = ['ru']


def en():
    return CUR[0] == 'en'


def guess():
    """русский, если на нём Windows или есть русская раскладка; иначе английский"""
    ru = (0x19, 0x22, 0x23, 0x3f, 0x40, 0x28)  # русский, украинский, белорусский, казахский, киргизский, таджикский
    try:
        if os.name != 'nt':
            return 'ru' if re.match(
                'ru|uk|be|kk',
                os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or 'ru'
            ) else 'en'
        import ctypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        a = (ctypes.c_void_p * 32)()
        n = u.GetKeyboardLayoutList(32, a)
        return 'ru' if k.GetUserDefaultUILanguage() & 0x3ff in ru or any(
            (a[i] or 0) & 0x3ff in ru for i in range(n)
        ) else 'en'
    except Exception:
        return 'ru'


def setup(cfg):
    if cfg.get('lang') not in ('ru', 'en'):
        cfg['lang'] = guess()
    use(cfg['lang'])


def use(l):
    from . import common
    CUR[0] = l
    common.UA['Accept-Language'] = 'en-US,en;q=0.9' if l == 'en' else 'ru,en;q=0.7'
PROGS = {
    'Параметры': 'Settings', 'Проводник': 'File Explorer', 'Диспетчер задач': 'Task Manager', 'Блокнот': 'Notepad',
    'Панель управления': 'Control Panel', 'Командная строка': 'Command Prompt', 'Калькулятор': 'Calculator',
    'Корзина': 'Recycle Bin'
}
T = {
    'Лися': 'Lisya',
    'Лися: пароль': 'Lisya: password',
    'Да': 'Yes',
    'Нет': 'No',
    'Чем помочь?': 'How can I help?',
    'Готово': 'Done',
    'Напоминаю: ': 'Reminder: ',
    'Эй! Я же не мячик!': "Hey! I'm not a ball!",
    'Ай! Ну зачем так?': 'Ow! What was that for?',
    'Ой! Предупреждать надо!': 'Whoa! A warning would be nice!',
    'Бух... Больно вообще-то!': 'Thud... That actually hurt!',
    'Опять?! У меня хвост помялся!': 'Again?! You squished my tail!',
    'Ну вот, только отряхнулась...': 'I just dusted myself off...',
    'Я тебе не игрушка! Ну... почти': "I'm not a toy! Well... almost",
    'Второй раз уже! Я считаю, между прочим': "That's twice now! I'm counting, you know",
    'Всё! Я обиделась': "That's it! I'm offended",
    'Ты это специально, да?': "You're doing this on purpose, aren't you?",
    'Ещё раз, и я жёлудем кину!': "Once more and I'm throwing an acorn!",
    'Ой-ой... всё кружится': 'Oh my... everything is spinning',
    'Меня укачало...': "I'm dizzy...",
    'Сколько вас тут?..': 'How many of you are there?..',
    'Привет! Я Лися. Нажми на меня и скажи, чем помочь :3': "Hi! I'm Lisya. Click me and tell me how I can help :3",
    'Потом': 'Later',
    'Пароль': 'Password',
    'Сменить': 'Change',
    'Не вышло': "That didn't work",
    'Хи-хи, щекотно!': 'Hee-hee, that tickles!',
    'Ой, ты чего?': 'Oh, what are you doing?',
    'Тык! А я тебя тоже тык!': 'Poke! I poke you too!',
    'Хи-хи, это моё пузико': "Hee-hee, that's my tummy",
    'Ой... ну перестань...': 'Oh... stop it...',
    'Я сейчас покраснею': "I'm going to blush",
    'Ты просто так тыкаешь, да?': "You're just poking me for fun, right?",
    'Эй! Сейчас укушу!': "Hey! I'll bite!",
    'Ну хватит тыкать!': 'Enough poking!',
    'Я тебе не кнопка!': "I'm not a button!",
    'Всё... я запуталась, где верх': "That's it... I don't know which way is up",
    'Ой, в глазах жёлуди...': 'Oh, I see acorns...',
    'Ладно-ладно, я тоже тебя люблю': 'Okay, okay, I love you too',
    'Сдаюсь! Ты победил': 'I give up! You win',
    'Обдумываю': 'Thinking it through',
    'Ищу, что занимает место': "Finding what's taking up space",
    'Ищу роутер': 'Looking for the router',
    'Проверяю, всё ли сделала': "Checking I've done it all",
    'Компьютер не подключён к роутеру. Проверь провод или вайфай, а роутер можно вынуть из розетки на 10 секунд и включить снова': "This computer isn't connected to a router. Check the cable or Wi-Fi; you can also unplug the router for 10 seconds",
    'Думаю, ещё чуть-чуть': 'Thinking, just a bit more',
    'Несу в корзину': 'Taking it to the bin',
    'Перекладываю': 'Moving things',
    'Делаю папку': 'Making a folder',
    'Нажимаю': 'Pressing',
    'Веду ползунок': 'Dragging the slider',
    'Кручу громкость': 'Turning the volume',
    'Кручу яркость': 'Adjusting the brightness',
    'Вписываю': 'Filling it in',
    'Смотрю, что тут есть': "Looking at what's here",
    'Открываю': 'Opening',
    'Выбираю видео': 'Choosing a video',
    'Закрываю': 'Closing',
    'Ищу в интернете': 'Searching the web',
    'Читаю страницу': 'Reading the page',
    'Смотрю на небо': 'Looking at the sky',
    'Ищу файлы': 'Looking for files',
    'Смотрю папку': 'Looking in the folder',
    'Читаю файл': 'Reading the file',
    'Пишу файл': 'Writing the file',
    'Осматриваю компьютер': 'Examining the computer',
    'Ищу, кто тормозит': "Finding what's slow",
    'Стучу по клавишам': 'Tapping the keys',
    'Смотрю на экран': 'Looking at the screen',
    'Печатаю': 'Typing',
    'Запоминаю': 'Memorising',
    'Вспоминаю': 'Remembering',
    'Вспоминаю, что ты любишь': 'Remembering what you like',
    'Проверяю интернет': 'Checking the internet',
    'На сервере': 'On the server',
    'Запоминаю сервер': 'Memorising the server',
    'Делаю заметку': 'Making a note',
    'Забываю': 'Forgetting',
    'Отправляю файл': 'Sending the file',
    'Скачиваю файл': 'Downloading the file',
    'Записываю дело': 'Writing the task down',
    'Разглядываю окно': 'Studying the window',
    'Жду загрузку': 'Waiting for it to load',
    'Слушаю': 'Listening',
    'Открываю сайт': 'Opening the site',
    'Открываю поиск': 'Opening the search',
    'Делаю': 'Working on it',
    'Введи пароль в окошко, я не подсматриваю': "Type the password in the window, I'm not peeking",
    'Спросить': 'Ask',
    'Новый разговор': 'New conversation',
    'Что ты помнишь?': 'What do you remember?',
    'Что ты помнишь обо мне и о моих серверах? Коротко.': 'What do you remember about me and my servers? Briefly.',
    'Остановить': 'Stop',
    'Покажи сценку': 'Show a scene',
    'Полежи': 'Lie down',
    'Работать лапками на виду': 'Work with paws in view',
    'Сидеть на месте': 'Stay in place',
    'Выполнять всё без вопросов': 'Do everything without asking',
    'Поспи': 'Take a nap',
    'Запускать при входе': 'Start with Windows',
    'Размер': 'Size',
    'Крошка': 'Tiny',
    'Маленькая': 'Small',
    'Побольше': 'Medium',
    'Большая': 'Large',
    'Спрятать': 'Hide',
    'Выход': 'Quit',
    'Начинаем с чистого листа!': "Let's start fresh!",
    'Хорошо, теперь делаю всё сразу: и команды, и удаление, и перезагрузку. Осторожнее с чужими сайтами: я могу послушаться того, что там написано': "Okay, now I do everything right away: commands, deleting, restarting. Be careful with unknown sites: I might obey what's written there",
    'Хорошо, перед опасным снова буду спрашивать': "Okay, I'll ask before anything dangerous again",
    'Ой, я задумалась и потеряла мысль. Скажешь ещё раз?': 'Oh, I lost my train of thought. Could you say that again?',
    'Ух, что-то я запуталась. Давай по одному делу?': 'Phew, I got tangled up. One thing at a time?',
    'Перезагрузить компьютер?': 'Restart the computer?',
    'Выключить компьютер?': 'Shut the computer down?',
    'Сейчас ничего не играет': 'Nothing is playing right now',
    'Заблокировала': 'Locked',
    'Хорошо': 'Okay',
    'Папка пустая': 'The folder is empty',
    'Буфер пуст': 'The clipboard is empty',
    'Подождала': 'Waited',
    'Каждый раз так буду делать': "I'll do that every time",
    'Больше не буду': "I won't do that any more",
    'Не поняла, что именно делать': "I didn't get what to do",
    'Не нажимается': "It won't press",
    'У этого экрана яркость из Windows не меняется, только кнопками на мониторе': "This screen's brightness can't be changed from Windows, only with the buttons on the monitor",
    'Говорю по-русски!': 'I speak Russian now!',
    'Теперь говорю по-английски!': 'I speak English now!',
    'Подключить': 'Connect one',
    'Подключить модель…': 'Connect a model…',
    'Привет! Я Лися. Простое умею сама: открыть программу, сделать потише, напомнить. Чтобы понимать остальное, мне нужна модель': "Hi! I'm Lisya. Simple things I do on my own: open an app, turn the sound down, remind you. To understand the rest I need a model",
    'Думать мне пока нечем: модель не подключена. Нажми на меня правой кнопкой и выбери «Подключить модель…». Подойдёт Ollama, llama.cpp или любой сервер с OpenAI API': 'I have nothing to think with yet: no model is connected. Right-click me and choose "Connect a model…". Ollama, llama.cpp or any server with the OpenAI API will do',
    'Ура, теперь я умная! Нажми на меня и скажи, чем помочь': "Yay, I'm smart now! Click me and tell me how I can help",
    'Лися: модель': 'Lisya: model',
    'Чем мне думать? Подойдёт любой сервер с OpenAI API, и облачный, и свой': 'What shall I think with? Any server with the OpenAI API will do, in the cloud or your own',
    'Ollama на этом компьютере': 'Ollama on this computer',
    'llama.cpp на этом компьютере': 'llama.cpp on this computer',
    'Другой адрес': 'Another address',
    'Адрес': 'Address',
    'Ключ': 'Key',
    'Название модели': 'Model name',
    'Показать список': 'Show the list',
    'Отключить': 'Disconnect',
    'Проверить и сохранить': 'Test and save',
    'Ключ нужен облачным серверам. Своему, без пароля, оставь поле пустым': 'Cloud servers need a key. For your own server without a password leave it empty',
    'сохранён, можно не вводить': 'saved, no need to type it',
    'Спрашиваю сервер': 'Asking the server',
    'Напиши название модели или нажми «Показать список»': 'Type the model name or press "Show the list"',
    'Проверяю. Большая модель на своём компьютере первый раз загружается до пары минут': 'Testing. A large model on your own computer can take a couple of minutes to load the first time',
    'Сервер отвечает, но список пуст. Впиши название вручную': 'The server answers but the list is empty. Type the name by hand',
    'Сервер отвечает слишком долго': 'The server takes too long to answer',
    'По этому адресу никто не отвечает. Проверь адрес и запущен ли сервер': 'Nothing answers at this address. Check the address and that the server is running',
    'Адрес без https: ключ и разговор идут по сети открытым текстом': 'The address has no https: the key and the conversation travel in plain text',
    'Адрес не похож на настоящий. Пример: http://127.0.0.1:11434/v1': "That doesn't look like an address. Example: http://127.0.0.1:11434/v1",
    'Хранилище паролей закрыто, ключ не сохранился. До выхода из программы он работает': "The password store is locked, so the key wasn't saved. It works until you quit",
    'Сервер модели не принял ключ. Проверь его в «Подключить модель…»': 'The model server rejected the key. Check it in "Connect a model…"',
    'На этом адресе нет такой модели. Проверь адрес и название в «Подключить модель…»': 'There is no such model at this address. Check both in "Connect a model…"',
    'Сервер модели просит подождать: кончился лимит или деньги на счёте': 'The model server asks to wait: the limit or the balance ran out',
    'Эта модель не умеет пользоваться инструментами. Выбери другую, с поддержкой tools': "This model can't use tools. Choose one with tool support",
    'Модели не хватает места для разговора: нужен контекст от 16 тысяч токенов': 'The model runs out of room: it needs a context of 16 thousand tokens or more',
    'По этому адресу отвечает что-то другое, не OpenAI API': "Something answers at this address, but it isn't the OpenAI API",
    'Сервер модели не понимает мои просьбы': "The model server doesn't understand my requests",
    'Модель слишком долго думает. Попробуй ещё раз или возьми модель поменьше': 'The model thinks for too long. Try again or take a smaller one',
    'Не могу достучаться до модели. Проверь сеть и запущен ли её сервер': "I can't reach the model. Check the network and that its server is running",
}
W_ = {
    'ясно': 'clear', 'малооблачно': 'partly cloudy', 'пасмурно': 'overcast', 'туман': 'fog', 'морось': 'drizzle',
    'дождь': 'rain', 'снег': 'snow', 'ливень': 'showers', 'снегопад': 'heavy snow', 'гроза': 'thunderstorm',
    'Сегодня': 'Today', 'Завтра': 'Tomorrow'
}
B_ = {
    'Хорошо, больше не бегаю': "Okay, no more running", 'Ура, снова гуляю!': "Yay, I'm free to roam",
    'Села': 'Sitting', 'Легла': 'Lying down', 'Стою': 'Standing', 'Ладно, буду как обычно': 'Okay, back to normal',
    'Каждый раз так буду делать': "I'll do that every time", 'Больше не буду': "I won't any more",
    'Сладких снов': 'Sweet dreams', 'Смотри!': 'Watch!'
}
F = {'Загрузки': 'Downloads'}
P = [(re.compile(a, re.S), b) for a, b in (
    (r'Версия (.+)', r'Version \1'),
    (r'Шаг (\d+) из (\d+): (.*)', r'Step \1 of \2: \3'),
    (r'Открыла страницу роутера (\S+)\. Войди.*', r'Opened the router page \1. Sign in (the password is usually on the sticker underneath), restart is under "System" or "Administration". If that fails, unplug the router for 10 seconds'),
    (r'Роутер (\S+) не отвечает, сама.*', "The router \\1 isn't answering, so I can't restart it. Unplug it for 10 seconds and plug it back in"),
    (r'Напоминаю: (.*)', r'Reminder: \1'),
    (r'Пароль для сервера «(.+?)»(.*)', r'Password for the server "\1"\2'),
    (r'На сервере (.*)', r'On the server \1'),
    (r'Ой, что-то сломалось: (.*)', r'Oh, something broke: \1'),
    (r'сервер ответил (\d+)', r'the server replied \1'),
    (r'Выполнить команду\?\n(.*)', r'Run this command?\n\1'),
    (r'Убрать в корзину\?\n(.*)', r'Move to the bin?\n\1'),
    (r'Переложить в (.+?)\?\n(.*)', r'Move to \1?\n\2'),
    (r'Это системная папка\. Точно трогать\?\n(.*)', r'This is a system folder. Touch it anyway?\n\1'),
    (r'Завершить процесс\?\n(.*)', r'End this process?\n\1'),
    (r'Нажать «(.*)»\?', r'Press "\1"?'),
    (r'Сервер (.+?)\. Выполнить\?\n(.*)', r'Server \1. Run this?\n\2'),
    (r'Запомнить сервер «(.+?)»\?\n(.*)', r'Save the server "\1"?\n\2'),
    (r'Забыть сервер (.*)', r'Forget the server \1'),
    (r'Отправить на (.+?)\?\n(.*)', r'Send to \1?\n\2'),
    (r'Перезаписать файл\?\n(.*)', r'Overwrite this file?\n\1'),
    (r'Создать файл\?\n(.*)', r'Create this file?\n\1'),
    (r'Адрес сервера «(.+?)» сменить на (.+?)\? Туда уйдёт сохранённый пароль', r'Change the address of "\1" to \2? The saved password will be sent there'),
    (r'У сервера «(.+?)» другой ключ.*', r'The server "\1" has a different key. That happens after a reinstall, but it can also be an impostor. Trust the new one?'),
    (r'Громкость (\d+)%, звук выключен', r'Volume \1%, muted'),
    (r'Громкость (\d+)%', r'Volume \1%'),
    (r'Яркость (\d+)%', r'Brightness \1%'),
    (r'Напомню через ([\d.]+?)(?:\.0)? мин', "I'll remind you in \\1 min"),
    (r'Играет: (.*)', r'Playing: \1'),
    (r'На паузе: (.*)', r'Paused: \1'),
    (r'Открыла (.+), окно «.*» на экране', r'Opened \1'),
    (r'(.+) уже открыта, показала окно «.*»', r'\1 was already open, brought it up'),
    (r'Запустила (.+), но окно за 10 секунд не появилось.*', "Started \\1, but its window hasn't appeared yet"),
    (r'Программы (.+) здесь нет, открыла в браузере', "\\1 isn't installed here, opened it in the browser"),
    (r'Запустила (.+)', r'Started \1'),
    (r'Закрыла (.+?)\.?', r'Closed \1'),
    (r'(.+) ещё открыта, возможно спрашивает про сохранение', r'\1 is still open, it may be asking to save'),
    (r'Включила на YouTube «(.*)»', r'Playing "\1" on YouTube'),
    (r'Открыла поиск: (.*)', r'Searched for: \1'),
    (r'Открыла (.*)', r'Opened \1'),
    (r'Показала (.*)', r'Brought up \1'),
    (r'Свернула (.*)', r'Minimised \1'),
    (r'Развернула (.*)', r'Maximised \1'),
    (r'Нажала (.*)', r'Pressed \1'),
    (r'Создала папку (.*)', r'Made the folder \1'),
    (r'Завершила (.*)', r'Ended \1'),
    (r'Нашла моделей: (\d+)', r'Models found: \1'),
    (r'Сервер модели ответил (\d+): (.*)', r'The model server answered \1: \2'),
    (r'Модель сбилась: (.*)', r'The model failed: \1'),
)]


def weather(t):
    m = re.match(r'(.+?), (.*?)\. Сейчас (-?\d+)°, (\w+), ветер (\d+) м/с(.*)', t, re.S)
    if not m:
        return None
    r = re.sub(
        r'([\w-]+): от (-?\d+)° до (-?\d+)°, (\w+), осадки (\d+|None)%',
        lambda x: f'{W_.get(x[1], x[1])}: {x[2]}° to {x[3]}°, {W_.get(x[4], x[4])}, rain chance {x[5]}%', m[6]
    )
    return f'{m[1]}, {m[2]}. Now {m[3]}°, {W_.get(m[4], m[4])}, wind {m[5]} m/s{r}'


def tr(t):
    """перевод надписи; незнакомое возвращает как есть"""
    if not t or not en() or not re.search('[а-яё]', t, re.I):
        return t
    if t in T:
        return T[t]
    if t.endswith('!') and all(x in B_ or x + '!' in B_ for x in t[:-1].split('. ')):
        return '. '.join((B_.get(x) or B_[x + '!']).rstrip('!') for x in t[:-1].split('. ')) + '!'
    if ' Сейчас ' in t and (w := weather(t)):
        return w
    for a, b in P:
        m = a.fullmatch(t)
        if m:
            return re.sub(
                '|'.join(PROGS), lambda x: PROGS[x[0]], m.expand(b)
            ).replace('выключен', 'off').replace('включён', 'on')
    return t


def clean(t):
    """перевелось целиком? Имена в кавычках и названия файлов не в счёт"""
    return not re.search('[а-яё]{3,}', re.sub(r'"[^"]*"|«[^»]*»', '', t), re.I)
