#!/usr/bin/env python3
"""vary.py — движение текста и цвет ролика: одни на весь ролик, а соседние сцены двигаются по-разному.

  python3 tools/vary.py имя            что выпало этому ролику
  python3 tools/vary.py имя --again    взять другое движение
Движения сценам раздаются сами: в reel.json ничего писать не надо.
Хочешь своё — впиши в сцену "move": "letters", "side": "left", "level": "low". Как на образце — "move": "ref".
"""
import hashlib, os, random, sys
import rm

MOVES = {"rise": "слова снизу", "letters": "буквы снизу, слово доезжает справа", "side": "слова сбоку навстречу", "wave": "буквы справа волной", "drift": "слова проявляются и всплывают"}
HANDS = {"мягкий": ["letters", "rise", "drift"], "волна": ["wave", "letters", "side"]}  # почерк ролика: три родных движения
STILL = {"subs", "insert", "around", "widget", "repeat", "bubble", "spaced"}          # своё движение, его не меняем
SIDES = {"shout", "rule", "say", "choice", "cta"}                                     # эти связки можно ставить к краю
FREE = {"insert", "spaced", "subs"}                                                  # их повторять можно
LIVE = {"orange": (248, 110, 19), "red": (234, 68, 74), "blue": (50, 138, 244), "coral": (226, 118, 84), "green": (53, 170, 117)}     # как цвет выглядит на слове


def start(name, salt=0):
    """почерк и место текста на весь ролик. Пишется в reel.json один раз, поэтому пересборка ничего не перемешает"""
    n = int(hashlib.sha1(name.encode()).hexdigest(), 16); L = list(HANDS); hand = L[(n + salt) % len(L)]; R = random.Random(n + salt)
    S = [["center", "center", R.choice(["left", "right"])], ["left", "left", "center"]][R.random() < 0.33]   # каждая третья связка встаёт иначе, чтобы кадр не застывал
    return {"hand": hand, "moves": HANDS[hand], "sides": S, "salt": salt}


def cast(S, V):
    """раздать сценам движение и место. Соседние сцены двигаются по-разному"""
    if not V: return S
    M, n, k, prev = V.get("moves") or [], {}, 0, None
    for s in S:
        if s.get("auto") or s.get("fx") in STILL: continue
        if "move" not in s and M: s["move"] = min([m for m in M if m != prev] or M, key=lambda m: (n.get(m, 0), M.index(m)))
        if s.get("move") == "ref": s.pop("move")
        prev = s.get("move"); n[prev] = n.get(prev, 0) + 1
        if s["fx"] in SIDES and "side" not in s and "x" not in s:
            d = V["sides"][k % len(V["sides"])]; k += 1
            if d != "center": s["side"] = d
    return S


def color(d):
    """цвет ролика: тот, что лучше читается на этой съёмке (одежда, фон под словами)"""
    import colorsys, glob
    from PIL import Image
    L = ("green", "orange", "coral", "blue"); P = []
    for f in sorted(glob.glob(os.path.join(d, "frames", "*.jpg"))):
        m = Image.open(f).convert("RGB"); w, h = m.size; P += list(m.crop((int(w * 0.2), int(h * 0.5), int(w * 0.8), int(h * 0.68))).resize((24, 16)).getdata())
    if not P: return L[0]
    lum = lambda c: sum(k * ((x / 255 / 12.92) if x / 255 <= 0.03928 else ((x / 255 + 0.055) / 1.055) ** 2.4) for k, x in zip((0.2126, 0.7152, 0.0722), c)); hue = lambda c: colorsys.rgb_to_hsv(*[x / 255 for x in c])
    def good(c):
        """доля точек под словами, на которых цвет виден"""
        a, H = lum(LIVE[c]), hue(LIVE[c])[0]; n = 0
        for p in P:
            b = lum(p); r = (max(a, b) + 0.05) / (min(a, b) + 0.05); q = hue(p); near = min(abs(H - q[0]), 1 - abs(H - q[0])) < 0.045 and q[1] > 0.3 and q[2] > 0.12; n += r >= (4.6 if near else 2.6)
        return n / len(P)
    S = {c: good(c) for c in L}; top = max(S.values()); return next(c for c in L if S[c] >= min(0.75, top - 0.08))


def check(S):
    """→ предупреждения: повторы внутри ролика"""
    X = [s["fx"] for s in S if not s.get("auto") and s.get("fx") not in FREE]; T = sorted({x for x in X if X.count(x) > 1})
    return ["эффект повторяется в ролике: %s. Есть чем заменить — замени: effects/CATALOG.md" % ", ".join(T)] if T else []


def about(R):
    V = R.get("vary") or {}
    if not V: return "движение текста — как на образце. Раздать разное: python3 tools/vary.py %s --again" % R["name"]
    return "движение текста: %s — %s. Одно на весь ролик" % (V["hand"], "; ".join(MOVES[m] for m in V["moves"]))


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    f = os.path.join(rm.reel_dir(a[0]), "reel.json"); R = rm.load(f)
    if "--again" in a: R["vary"] = start(R["name"], (R.get("vary") or {}).get("salt", 0) + 1); rm.save(f, R)
    print(about(R))


if __name__ == "__main__": main(sys.argv[1:])
