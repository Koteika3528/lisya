"""То же, что в lite.py, для просьб на английском"""
import re
TALK = [(r"(hi|hello|hey|hiya|good (morning|afternoon|evening))( there| lisya)?", ('Hi! So happy to see you :3', "Hey hey! What shall we do?", 'Oh, you came to chat? Yay!')),
    (r"(hi,? |hey,? )?(how are you( doing)?|how's it going|what's up|what are you doing|how do you feel)( today)?", ('Great, nibbling an acorn! And you?', "Good! Sitting here, wagging my tail. How about you?", "Best ever! I was riding windows")),
    (r"(thanks|thank you|thx|ty)( so much| a lot| very much)?( lisya)?|(thanks,? )?(you're|you are) (the best|great|awesome|amazing|sweet|cute|smart|wonderful)|(good (girl|job)|well done|nice|awesome|cool|great)", ("Aww, that's so nice...", 'Hee-hee, I tried my best!', 'Yip! Call me any time')),
    (r"i (really )?(love|like) you", ("Oh... you... I'm going to blush all over", 'I... um... love you too', 'Really really? Oh...')),
    (r"bye( bye)?|goodbye|see you( later| tomorrow)?|good night|gn", ("Bye-bye! I'll keep watch here", "See you! Don't forget me", "Sweet dreams! I'll curl up soon too")),
    (r"(so )?(who are you|what are you|what's your name|what is your name)", ("I'm Lisya! I live here on your desktop", "I'm just Lisya! I love acorns and riding windows")),
    (r"(tell me |tell )?(a |another )?joke|make me laugh|say something funny", ('Why do programmers mix up Halloween and Christmas? Because OCT 31 equals DEC 25!', 'A fox walks into the internet, and there are cookies. She ate them all!', 'My tail is so fluffy it has its own time zone!')),
    (r"i('m| am| feel)( so)? (sad|bored|lonely|down)", ("Come here, I'll hug you with my tail. Want me to play something nice?", "I'm right here. Want me to find a funny video?"))]


def norm(t):
    return re.sub(
        r'^(lisya|hey lisya)[, ]+|[, ]+(lisya)$', '', re.sub(r'[!.?)( ]+$', '', t.lower().replace('’', "'").strip())
    )


def chat(t):
    import random
    q = norm(t)
    return next((random.choice(a) for r, a in TALK if re.fullmatch(r, q)), None)
DO = [
    (r'wave( at me| to me| your paw)?|say hi', 'wave'), (r'dance( for me)?|do a dance', 'dance'),
    (r'(do a )?(back)?flip|somersault|do a somersault', 'flip'), (r'jump', 'jump'), (r'blush|be shy', 'shy'),
    (r'(send|give|blow) (me )?a kiss|kiss( me)?|(send|give) (me )?(a )?hearts?', 'kiss'), (r'juggle', 'juggle'),
    (r'(do|show me|show)( me)? (a )?(magic )?trick|do magic', 'magic'), (r'(catch|chase) your tail', 'tail'),
    (r'(drink|have) (some )?tea', 'tea'), (r'sit( down)?', 'sit'), (r'lie( down)?', 'lie'),
    (r'(go to )?sleep', 'sleep')
]


def deed(x):
    return next((a for r, a in DO if re.fullmatch(r, x.strip())), None)


def body(q):
    m = re.fullmatch(
        r"(?:every time|each time|whenever|always when) i (?:write|text|message|type)(?: to)?(?: you)?(?: something)?,? ?(?:then )?(.+)",
        q
    ) or re.fullmatch(r"(.+?) (?:every time|each time|whenever) i (?:write|text|message|type)(?: to)?(?: you)?", q)
    if m:
        a = deed(m[1])
        return {'each_message': a} if a else None
    if re.fullmatch(
        r"(stop|don't|no more|quit) (wav\w+|danc\w+|flip\w*|jump\w*)( every time| each time| when i write)?", q
    ):
        return {'each_message': 'none'}
    if re.fullmatch(
        r"(don't|do not|stop|quit) (run|running|walk|walking|move|moving|wander|wandering)( around| about)?|stay( still| here| there| put| in place)?|freeze|calm down|stand still|stop running back and forth",
        q
    ):
        return {'move': 'stay'}
    if re.fullmatch(
        r"(you can |you may |go )?(run|walk|move|wander|roam)( around| about| freely)?( again)?|act (normal|normally|as usual)|behave (as usual|normally)",
        q
    ):
        return {'move': 'free', 'pose': 'any'}
    if re.fullmatch(r"(sit|sit down|have a seat|take a seat)( here| there| quietly)?", q):
        return {'pose': 'sit', 'move': 'stay'}
    if re.fullmatch(r"(lie|lie down|lay down)( here| there)?", q):
        return {'pose': 'lie', 'move': 'stay'}
    if re.fullmatch(r"(stand|stand up|get up)", q):
        return {'pose': 'any'}
    if re.fullmatch(r"(go to |go )?(sleep|bed)|take a nap|have a nap|nap", q):
        return {'now': 'sleep'}
    a = deed(q)
    return {'now': a} if a and a not in ('sit', 'lie', 'sleep', 'tea') else None
WORD = {'a': 1, 'an': 60, 'five': 5, 'ten': 10, 'fifteen': 15, 'twenty': 20, 'thirty': 30, 'half an': 30}


def remind(q):
    """только само напоминание. Просят заодно что-то ещё: пусть разбирается модель"""
    if re.search(r'\band (then |also )?(turn|make|open|close|play|mute|set)\b', q):
        return None
    m = re.match(
        r"(?:remind|wake)(?: me)?(?: up)? in (?:(\d+)|(half an|an|a|five|ten|fifteen|twenty|thirty)) ?(min\w*|hours?|h\b)\s*(.*)",
        q
    )
    if m:
        h = m[3].startswith('h')
        k = float(m[1] or WORD[m[2]])
        k = k * 60 if h and m[1] else k
        return 'timer', {'minutes': k, 'text': re.sub('^(that |to |about )', '', m[4]) or "It's time!"}
    m = re.fullmatch(r"remind me (?:that |to |about )?(.+?) in (\d+) ?(min\w*|hours?)", q)
    if m:
        return 'timer', {'minutes': float(m[2]) * (60 if m[3].startswith('h') else 1), 'text': m[1]}
    return None


def quick(t, sites):
    q = re.sub(
        r"^(lisya|hey lisya)[, ]+|^(can|could|would|will) you (please )?|\b(please|pls)\b[, ]*|[, ]+for me$", '',
        re.sub(r'[!.?]+$', '', t.lower().replace('’', "'").strip())
    ).strip(' ,')
    if re.search('[а-яё]', q):
        return None
    b = body(q)
    if b:
        return 'behave', b
    m = re.fullmatch(
        r"(?:open|launch|start|run|show me|go to)(?: up)? (?:the )?(web )?(.{2,40}?)( app| website| site| in (?:the |my )?browser| in chrome)?",
        q
    )
    if m and (l := sites(m[2])):
        return ('open_url', {'url': l[0][1]}) if (m[1] or m[3] and m[3] != ' app') and len(l) == 1 else ('open_app', {'name': m[2]})
    if q.startswith(('remind', 'wake')):
        return remind(q)
    if len(q) > 80 or re.search(r",|\band\b|\bthen\b|\bif\b", q):
        return None
    m = re.search(r'\b(\d{1,3})\b', q)
    n = int(m[1]) if m else None
    snd = re.search(r'\b(sound|volume|louder|quieter)\b', q)
    if re.fullmatch(
        r'(open|play|put on|show me|show) (something|anything|a video|some video|any video|a random video|some music)( on youtube)?',
        q
    ):
        return 'play_video', {}
    v = re.fullmatch(r'(?:play|put on|find|open) (.{2,60}) on youtube', q)
    if v:
        return 'play_video', {'query': re.sub('^(the )?(video|song) ', '', v[1])}
    if snd and n is not None and n <= 100:
        return 'volume', {'action': 'set', 'value': n}
    if re.search(r'\bunmute\b|(turn|put) (the )?sound (back )?on|turn on (the )?sound', q):
        return 'volume', {'action': 'unmute'}
    if re.fullmatch(r'mute( (it|the (sound|computer|pc|volume)))?|turn (off (the )?sound|(the )?sound off)', q):
        return 'volume', {'action': 'mute'}
    if re.fullmatch(
        r"(make it )?(a bit |a little )?(quieter|softer)|(turn|volume) (it |the (volume|sound) )?down( a bit| a little)?|turn down the (volume|sound)",
        q
    ):
        return 'volume', {'action': 'down'}
    if re.fullmatch(
        r"(make it )?(a bit |a little )?louder|(turn|volume) (it |the (volume|sound) )?up( a bit| a little)?|turn up the (volume|sound)",
        q
    ):
        return 'volume', {'action': 'up'}
    if re.search(r'\b(brightness|brighter|dimmer|darker|dim the screen)\b', q):
        return 'brightness', {'action': 'set', 'value': n} if n is not None else {
            'action': 'down' if re.search('darker|dim|lower|down|decrease|reduce', q) else 'up'
        }
    if re.fullmatch(r'(pause|unpause|resume|continue)( (it|the )?(music|video|song)?)?|stop the (music|video)', q):
        return 'media', {'action': 'play_pause'}
    if re.fullmatch(
        r'(play |skip to )?(the )?next( (track|song|video|one))?|skip( (this|it))?( (track|song|video))?', q
    ):
        return 'media', {'action': 'next'}
    if re.fullmatch(r'(play )?(the )?previous (track|song|video|one)', q):
        return 'media', {'action': 'previous'}
    if re.fullmatch(r"what's playing|what is playing", q):
        return 'media', {'action': 'status'}
    if re.fullmatch(r'lock( (the |my )?(computer|pc|screen|laptop))?', q):
        return 'power', {'action': 'lock'}
    m = re.search(r"weather.*?\b(?:in|for) ([a-z-]+(?: (?!today|tomorrow|now)[a-z-]+){0,2})", q)
    if m:
        return 'weather', {'city': m[1].title()}
    m = re.fullmatch(r"(minimi[sz]e|maximi[sz]e|bring up) (?:the )?([\w .+-]{2,30}?)(?: window)?", q)
    if m:
        return 'window', {'name': m[2], 'action': {'mi': 'min', 'ma': 'max', 'br': 'show'}[m[1][:2]]}
    m = re.fullmatch(
        r'(?:open|show)(?: me)? (?:the |my )?(downloads|documents|desktop|pictures|music|videos)(?: folder)?', q
    )
    if m:
        return 'open_path', {'path': m[1]}
    m = re.fullmatch(r"(?:close|quit) (?:the )?([\w .+-]{2,30})", q)
    if m and not re.search(r'computer|pc|laptop|screen|light|window|everything|all|this|that|tab', m[1]):
        return 'close_app', {'name': m[1]}
    m = re.fullmatch(r"(?:open|launch|start|run)(?: up)? (?:the )?([\w .+-]{2,30}?)(?: app)?", q)
    if m and not re.search(r'file|folder|site|video|music|last|page|link|it\b|this|that|\.\w{2,4}$', m[1]):
        return 'open_app', {'name': m[1]}
    if re.fullmatch(r'save (it|this|the (file|document))', q):
        return 'press_keys', {'keys': 'ctrl+s'}
    return None
