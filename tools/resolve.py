"""resolve.py — план ролика → точные сцены. Время слов берётся из речи (words.json), нейронка его не угадывает.

Сцена в reel.json: {"plan": 3, "fx": "number", "words": ["2,5", "рабочих дня"], "say": ["два с половиной", null]}
  plan   номер плана (склейка — склейка), границы ставятся сами. [3, 4] — держится через склейку. Нужна часть плана: добавь from и/или to в секундах
  words  что написано на экране
  say    как это звучит, если написано не так, как сказано (null — так же, как написано)
  hits   можно задать время руками, но обычно не нужно
  tail   true — слова сцены стоят, а остальная речь плана бежит под ними мелкой строкой ("[" — в скобках, "spaced" — вразрядку)
Всё, что не занято сценами, само закрывается субтитрами (в reel.json "subs": false — выключить).
"""
import difflib, hashlib, json, os, re
import rm, vary

SHORT = set("и в на с к а но не что за по из у о от до для это ты я мы он она они вы же ли бы то как где кто так ну да со во об при".split())
FULL = {"card", "widget", "step"}   # закрывают весь кадр
SILENT = {"around", "bubble"}                     # их слова не обязаны звучать в речи
QUIET = SILENT | {"widget", "insert"}                                       # остаток речи под ними не показываем и не требуем
TAIL = {"list", "say", "rule", "ladder", "number", "shout", "plate", "cta", "card", "choice"}
NOACC = {"rule", "number", "shout", "around"}                       # у них свой цвет с образца, общий акцент ролика их не красит


def full(s):
    """сцена закрывает лицо целиком?"""
    if s.get("bg") is False: return False
    return s["fx"] in FULL or (s["fx"] in ("say", "list") and bool(s.get("bg")))


def plans(reel):
    c = reel["cuts"]; return [(c[i], c[i + 1]) for i in range(len(c) - 1)]


def face(reel, a, b):
    """где лицо на отрезке a–b: [x, y, ширина, высота] в макете 1080×1920 или None (faces пишет plans.py)"""
    F = reel.get("faces") or []; L = [F[i] for i, (x, y) in enumerate(plans(reel)) if i < len(F) and F[i] and min(b, y) - max(a, x) > 0.05]
    if not L: return None
    x0, y0 = min(f[0] for f in L), min(f[1] for f in L); return [x0, y0, max(f[0] + f[2] for f in L) - x0, max(f[1] + f[3] for f in L) - y0]


def at(w): return w[0] + min(0.15, (w[1] - w[0]) / 2)                                # к какому плану относится слово на самой склейке


def same(a, b):
    if not a or not b: return False
    if a == b: return True
    if min(len(a), len(b)) >= 4 and (a.startswith(b) or b.startswith(a)): return True
    return min(len(a), len(b)) >= 4 and difflib.SequenceMatcher(None, a, b).ratio() >= (0.7 if min(len(a), len(b)) >= 6 else 0.75)


def find(W, phrase, i0, t1):
    """индекс слова, с которого звучит фраза, не раньше i0 и до секунды t1"""
    toks = [x for x in (rm.NORM(w) for w in str(phrase).split()) if x]
    if not toks: return None
    for k in range(i0, len(W)):
        if at(W[k]) >= t1: break
        if same(rm.NORM(W[k][2]), toks[0]) and (len(toks) == 1 or k + 1 >= len(W) or same(rm.NORM(W[k + 1][2]), toks[1])): return k
    for tok in sorted(toks, key=len, reverse=True):                                   # первое слово распозналось иначе — цепляемся за самое длинное
        if len(tok) < 4: break
        for k in range(i0, len(W)):
            if at(W[k]) >= t1: break
            if same(rm.NORM(W[k][2]), tok): return max(i0, k - toks.index(tok))
    return None


def hits(s, W, key, texts, say, err):
    """время каждого слова сцены"""
    got = s.get(key); out = []; i = i0 = next((k for k, w in enumerate(W) if at(w) >= s["from"]), len(W)); free = s["fx"] in SILENT; step = min(0.2 if s["fx"] == "around" else 0.6, (s["to"] - s["from"]) * 0.5 / max(1, len(texts)))
    for n, t in enumerate(texts):
        if isinstance(got, list) and n < len(got) and isinstance(got[n], (int, float)): out.append(round(float(got[n]), 3)); continue
        ph = say[n] if isinstance(say, list) and n < len(say) and say[n] else t
        if not rm.NORM(ph): out.append("—"); continue                                 # пустая строка или знак «×»: встанет между соседями
        k = find(W, ph, i, s["to"])
        if k is None: k = find(W, ph, i0, s["to"])                                     # главное слово часто стоит на экране первым, хотя звучит вторым
        if k is None and free:
            last = max([x for x in out if isinstance(x, float)] or [s["from"] - 1]); out.append(round(max(s["from"] + 0.15 + n * step, last + 0.12), 3)); continue
        if k is None:
            near = " ".join(w[2] for w in W if s["from"] <= at(w) < s["to"])
            err.append("%s: фраза «%s» не звучит в этом месте. Тут говорят: «%s». Поправь слова или добавь say" % (s["id"], ph, near)); out.append(None); continue
        out.append(round(max(s["from"], W[k][0]), 3)); i = k + 1; s["_i"] = max(s.get("_i", 0), k + len(str(ph).split()))
    for n, x in enumerate(out):
        if x != "—": continue
        a = next((y for y in reversed(out[:n]) if isinstance(y, float)), None); b = next((y for y in out[n + 1:] if isinstance(y, float)), None)
        out[n] = round((a + b) / 2 if a is not None and b is not None else b if b is not None else a if a is not None else s["from"], 3)
    return out


def shown(w):
    """слово для субтитра: строчными, без знаков; латиница и цифры как есть"""
    t = re.sub(r"^[^\w«»%₽$+-]+|[^\w«»%₽$?!+]+$", "", w); return t if re.search(r"[A-Za-z0-9]", t) else t.lower()


def chunks(ws, maxc=16, maxw=3):
    """куски субтитров: 1–3 слова, не рвём предлоги, новая мысль — новый кусок"""
    out, cur = [], []
    def flush():
        nonlocal cur
        if cur: out.append(cur)
        cur = []
    for i, w in enumerate(ws):
        t = shown(w[2])
        if not t: continue
        if cur:
            text = " ".join(shown(x[2]) for x in cur)
            stop = re.search(r"[.!?…]$", cur[-1][2]) or (re.search(r"[,:;—]$", cur[-1][2]) and rm.NORM(cur[-1][2]) not in SHORT)
            if len(text) + 1 + len(t) > maxc or len(cur) >= maxw or w[0] - cur[-1][1] > 0.3 or stop:
                tail = []
                while len(cur) > 1 and rm.NORM(cur[-1][2]) in SHORT and not re.search(r"[.,!?…:;—]$", cur[-1][2]) and w[0] - cur[-1][1] <= 0.3: tail.insert(0, cur.pop())
                flush(); cur = tail
        cur.append(w)
    flush()
    return [(" ".join(shown(x[2]) for x in c), round(c[0][0], 3)) for c in out]


def build(reel, W):
    """→ (сцены с точным временем, ошибки)"""
    P, err, out = plans(reel), [], []
    for n, src in enumerate(reel.get("scenes", [])):
        s = json.loads(json.dumps(src)); s["id"] = "s%02d" % (n + 1)
        if "plan" in s:
            p = s["plan"] if isinstance(s["plan"], list) else [s["plan"]]             # [3, 4] — сцена держится через склейку
            if not p or any(not isinstance(k, int) or not 1 <= k <= len(P) for k in p) or p[-1] < p[0]: err.append("%s: нет плана %s, всего их %d" % (s["id"], s["plan"], len(P))); continue
            a, b = P[p[0] - 1][0], P[p[-1] - 1][1]; s["from"] = max(a, float(s.get("from", a))); s["to"] = min(b, float(s.get("to", b)))
        if "from" not in s or "to" not in s: err.append("%s: укажи plan (номер плана)" % s["id"]); continue
        if reel.get("accent"):
            s["tone"] = reel["accent"]                                                # плашки и стикеры одного тона на весь ролик
            if "accent" not in s and s.get("fx") not in NOACC: s["accent"] = reel["accent"]
        if s["to"] - s["from"] < 0.2: err.append("%s: слишком короткая, %.2f с" % (s["id"], s["to"] - s["from"])); continue
        w = s.get("words") or []
        if s.get("fx") == "repeat" and isinstance(s.get("hits"), list): pass
        elif s.get("fx") == "repeat": s.pop("hits", None)
        elif s.get("fx") == "spaced": s["hits"] = [s["from"]]
        elif s.get("fx") in ("widget", "insert") and not s.get("say"): s["hits"] = [s["from"] + 0.1]
        elif w: s["hits"] = hits(s, W, "hits", w, s.get("say"), err)
        if reel.get("vary") and full(s) and "from" not in src and s.get("hits") and not s.get("small") and min(s["hits"]) - s["from"] > 1:      # пустую карточку до первого слова никто не ждёт: пусть пока будет лицо
            s["from"] = round(max(s["from"], min(min(s["hits"]) - 0.55, s["to"] - rm.catalog().get(s["fx"], {}).get("min", 1))), 3)
        if s.get("small"): s["smallHits"] = hits(s, W, "smallHits", s["small"], s.get("saySmall"), err)
        if s.get("number") and "numberHit" not in s:
            k = find(W, s.get("sayNumber") or s["number"], next((k for k, x in enumerate(W) if at(x) >= s["from"]), len(W)), s["to"]); s["numberHit"] = round(W[k][0], 3) if k is not None else s["from"] + 0.4
        k = s.pop("_i", None); t = s.pop("tail", None); rest = [x for x in W[k:] if at(x) < s["to"]] if k else ([x for x in W if s["from"] <= at(x) < s["to"]] if t else [])
        if t and s["fx"] not in TAIL: err.append("%s: под %s бегущая строка не ставится (tail)" % (s["id"], s["fx"])); t = None
        if t and isinstance(t, str): s.setdefault("tailStyle", t)
        if isinstance(t, list): s["tail"] = t; s["tailHits"] = hits(s, W, "tailHits", t, None, err); s.pop("_i", None)
        elif t:
            c = chunks(rest, 18)
            if c: s["tail"] = [q[0] for q in c]; s["tailHits"] = [max(s["from"], round(q[1] - 0.03, 3)) for q in c]
        elif s["fx"] not in QUIET and len(rest) > 1 and rest[-1][1] - rest[0][0] > 0.7:
            err.append("%s: после слов сцены ещё звучит «%s», а на экране этого нет. Либо \"to\": %.2f, и дальше сами пойдут субтитры, либо \"tail\": true, и эти слова побегут под титром, либо допиши их в say последней строки, если смысл уже на экране" % (s["id"], " ".join(x[2] for x in rest), rest[0][0] - 0.02))
        out.append(s)
    out.sort(key=lambda s: s["from"])
    if reel.get("subs", True) is not False:
        cover = [(s["from"], s["to"]) for s in out if not (s["fx"] == "insert" and not s.get("words"))]; ins = [(s["from"], s["to"]) for s in out if s["fx"] == "insert"]
        for n, (a, b) in enumerate(P):
            free, t = [], a
            for x, y in sorted(cover):
                if y <= a or x >= b: continue
                if x - t > 0.25: free.append((t, x))
                t = max(t, y)
            if b - t > 0.25: free.append((t, b))
            for m, (x, y) in enumerate(free):
                ws = [w for w in W if x <= at(w) < y]
                if not ws: continue
                c = chunks(ws); z = {"id": "p%02d%s" % (n + 1, "abc"[m] if len(free) > 1 and m < 3 else ""), "fx": "subs", "from": x, "to": y, "words": [q[0] for q in c], "hits": [max(x, q[1] - 0.03) for q in c], "auto": True, "plan": n + 1}
                if any(i <= x and y <= j for i, j in ins): z["insert"] = True
                if reel.get("subsColor"): z["color"] = reel["subsColor"]
                y0 = subs_y(reel, n)
                if y0: z["y"] = y0
                out.append(z)
        out.sort(key=lambda s: (s["from"], s["fx"] != "insert"))
    broll = [(s["from"], s["to"]) for s in out if s["fx"] == "insert"]
    for s in out:                                                                     # эффект сам встанет ниже подбородка; подвинули руками (y) — значит, так и надо
        if full(s) or s["fx"] in ("around", "bubble", "insert", "subs") or any(a <= s["from"] + 0.02 and s["to"] <= b + 0.02 for a, b in broll): continue
        f = face(reel, s["from"], s["to"])
        if f: s["face"] = f
    vary.cast(out, reel.get("vary")); return out, err


def subs_y(reel, n):
    """субтитры на одной высоте во всём ролике, ниже всех подбородков. На сверхкрупном плане, где подбородок у края кадра, — над головой"""
    if reel.get("subsY"): return reel["subsY"]
    F = reel.get("faces") or []; low = max([f[1] + f[3] for f in F if f and f[1] + f[3] <= 1376] or [0]) + 104; f = F[n] if n < len(F) else None
    if f and f[1] + f[3] > 1376: top = round(f[1] - 0.35 * f[3] - 40); return top if top >= 320 else 1480
    return low if low > 1062 else None


def base(reel):
    """общие настройки ролика, от которых меняется картинка"""
    return key({k: reel.get(k) for k in ("entry", "shade", "fonts", "faces")})


def key(s):
    """отпечаток сцены: поменялась сцена — прошлая проверка не считается"""
    return hashlib.sha1(json.dumps({k: v for k, v in s.items() if k not in ("id", "auto")}, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]


NUM = "ноль од[и]?н[ао]? дв[ае] двух три трех четыре четырех пять пяти шесть семь восемь девять десять \\w+надцать двадцать тридцать сорок \\w+десят сто двести триста тысяч\\w* миллион\\w* полтора половин\\w* процент\\w*".split()
CUES = [                                                                             # что звучит → чем показать: (почему, признак, эффекты)
    ("деньги", r"₽|\bруб|тысяч|миллион|\bцен[аыу]|стоит\b|доход|зарабат", ["number", "widget"]),
    ("набор, возможности", r"анимаци|функци|вариант|способ|инструмент|прием|фишк|шаблон", ["around", "list"]),
    ("число", r"\d|\b(%s)\b" % "|".join(NUM), ["number", "widget"]),
    ("пункт по порядку", r"\b(перв|втор|трет|четв[её]рт|пят)(ое|ый|ой|ая|ий|ье|ья)\b|во-первых|во-вторых|в-третьих", ["step", "rule", "say"]),
    ("рутина, одно и то же", r"снова|опять|повтор|кажд\w+ раз|одно и то же|рутин|постоянно", ["repeat"]),
    ("одно против другого", r"\bа не\b|\bвместо\b|раньше|сначала", ["say", "rule"]),
    ("выбор", r"\bили\b", ["choice"]),
    ("ошибка или запрет", r"ошибк|нельзя|неправильн|хватит|убер|забудь|перестан|не надо", ["plate", "shout"]),
    ("чужие слова", r"спрос|пиш[еу]т|написал|говорят|сказал|отвеча", ["bubble"]),
    ("вывод", r"это значит|поэтому|выходит|получается|\bитог|вот почему|на самом деле", ["say", "rule"]),
    ("команда", r"\b(настрой|сделай|поставь|ставь|возьми|запомни|смотри|начни|попробуй)", ["shout", "plate"]),
]


def picks(ws, L, n, last):
    """[(эффект, почему)] для плана: по речи и длине"""
    C, t, out, seen, L2 = rm.catalog(), " ".join(w[2] for w in ws).lower().replace("ё", "е"), [], set(), []
    if n == 1: out.append(("первый кадр", ["ladder", "number", "choice"]))
    if last: out.append(("призыв", ["cta"]))
    if len(re.findall(r",|\bи\b", t)) >= 3 and L > 2.4: out.append(("перечисление", ["around", "list"]))
    if not last: out += [(why, F) for why, rx, F in CUES if re.search(rx.replace("ё", "е"), t)]
    for why, F in out:
        F = [f for f in F if f not in seen and C[f]["min"] <= L + 0.05]; seen |= set(F); L2 += [(f, why) for f in F]
    if not L2 and L >= 1.8: L2 = [(f, "главная мысль") for f in ("rule", "say", "spaced") if C[f]["min"] <= L + 0.05]
    return L2


def hint(ws, L, n, last):
    """подсказка строкой, а не приказ"""
    G = {}
    for f, why in picks(ws, L, n, last): G.setdefault(why, []).append(f)
    return "; ".join("%s (%s)" % (", ".join(F), why) for why, F in list(G.items())[:5]) or "субтитры"


def table(reel, W):
    """планы и речь по ним, чтобы раскладывать эффекты"""
    L, P = [], plans(reel)
    for n, (a, b) in enumerate(P):
        ws = [w for w in W if a <= at(w) < b]
        L.append("план %-2d  %6.2f–%-6.2f (%.1f с)  %s" % (n + 1, a, b, b - a, " ".join(w[2] for w in ws) or "—"))
        L.append("         " + "  ".join("%s %.2f" % (w[2], w[0]) for w in ws))
        if ws: L.append("         подойдёт: " + hint(ws, b - a, n + 1, n == len(P) - 1))
    return "\n".join(L) + "\n\n«Подойдёт» — подсказка по речи и длине, а не приказ. Эффект нужен примерно каждому второму плану, на остальных лицо с субтитрами."
