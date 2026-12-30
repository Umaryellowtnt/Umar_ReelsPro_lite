#!/usr/bin/env python3
"""check.py — проверка плана до сборки: слова, длина, время, ритм, повторы.

  python3 tools/check.py имя
Ошибки (✗) сборку не пускают. Предупреждения (!) — посмотреть и либо исправить, либо объяснить человеку.
"""
import os, re, sys
import rm, resolve, vary

ACCENTS = ("orange", "coral", "green", "blue", "red", "light", "wine", "peach")


def check(d):
    """→ (сцены, ошибки, предупреждения)"""
    R = rm.load(os.path.join(d, "reel.json")); W = rm.load(os.path.join(d, "words.json"), []); C = rm.catalog(); E, H = [], []
    S, bad = resolve.build(R, W); E += bad; mine = [s for s in S if not s.get("auto")]; 
    if not mine: E.append("в reel.json нет ни одной сцены: разложи эффекты по plan.txt (каталог: effects/CATALOG.md)")
    if not W: H.append("нет words.json: время слов взять неоткуда, субтитров не будет (python3 tools/words.py %s)" % os.path.basename(d))
    for s in mine:
        i, f = s["id"], s.get("fx"); c = C.get(f)
        if not c: E.append("%s: нет эффекта «%s». Список: effects/CATALOG.md" % (i, f)); continue
        w = s.get("words") or []; need = len([x for x in c["slots"] if not x.get("opt")]); L = s["to"] - s["from"]
        if len(w) < need: E.append("%s %s: нужно слов: %d (%s), а есть %d" % (i, f, need, ", ".join(x["name"] for x in c["slots"] if not x.get("opt")), len(w)))
        if len(w) > len(c["slots"]): E.append("%s %s: лишние слова, помещается %d" % (i, f, len(c["slots"])))
        for t, x in zip(w, c["slots"]):
            if len(str(t)) > x["max"]: E.append("%s %s: «%s» — %d букв, а в место «%s» влезает %d. Скажи короче" % (i, f, t, len(str(t)), x["name"], x["max"]))
            if x.get("one") and " " in str(t).strip(): E.append("%s %s: в место «%s» идёт одно слово, а стоит «%s»" % (i, f, x["name"], t))
        if L < c["min"] - 0.05: E.append("%s %s: сцена %.1f с, а эффекту нужно от %.1f с. Возьми короткий эффект или держи его через склейку: \"plan\": [3, 4]" % (i, f, L, c["min"]))
        h = [x for x in s.get("hits") or [] if isinstance(x, (int, float))]
        if any(b < a - 0.01 for a, b in zip(h, h[1:])) and f in ("card", "cta", "list", "say", "step"): E.append("%s %s: слова звучат не в том порядке, в каком стоят: %s" % (i, f, " / ".join("%s %.2f" % q for q in zip(w, h))))
        if h and s["to"] - max(h) < 0.3 and f not in ("repeat", "spaced"): H.append("%s %s: последнее слово видно только %.2f с" % (i, f, s["to"] - max(h)))
        if s.get("file") and not any(os.path.exists(os.path.join(b, os.path.expanduser(s["file"]))) for b in ("", d, rm.ROOT)): E.append("%s %s: нет файла %s" % (i, f, s["file"]))
        if c.get("extra", {}).get("file") and not s.get("file") and not c.get("fileopt"): E.append("%s %s: нужен file — путь к фото или видео" % (i, f))
        for k, v in dict(c.get("choices", {}), look=["dim", "blur", "bw"], move=list(vary.MOVES) + ["ref"], side=["left", "center", "right"], level=["low", "high"]).items():
            if s.get(k) is not None and s[k] not in v: E.append("%s %s: %s бывает %s, а стоит «%s»" % (i, f, k, " | ".join(map(str, v)), s[k]))
        if isinstance(s.get("accent"), str) and s["accent"] not in ACCENTS and not re.match(r"^#[0-9a-fA-F]{6}$", s["accent"]): E.append("%s %s: accent бывает %s или свой цвет вида #RRGGBB, а стоит «%s»" % (i, f, " | ".join(ACCENTS), s["accent"]))
        if s.get("look") and resolve.full(s): H.append("%s %s: look не виден, карточка и так закрывает съёмку" % (i, f))
    P = resolve.plans(R)
    for a, b in zip(mine, mine[1:]):
        if b["from"] < a["to"] - 0.02 and "insert" not in (a["fx"], b["fx"]): E.append("%s и %s накладываются: %.2f–%.2f" % (a["id"], b["id"], b["from"], a["to"]))
        if a["fx"] == b["fx"] and a["fx"] not in ("insert",): H.append("%s и %s: один и тот же эффект «%s» подряд, возьми другой" % (a["id"], b["id"], a["fx"]))
    n = {}
    for s in mine: n[s["fx"]] = n.get(s["fx"], 0) + 1
    for f, k in n.items():
        if k > (1 if f in ("ladder", "around", "widget") else 3): H.append("эффект «%s» стоит %d раз за ролик — много, замени часть" % (f, k))
    if P:
        T = P[-1][1] - P[0][0]; tx = sum(s["to"] - s["from"] for s in mine if s["fx"] != "insert") / T * 100; full = sum(s["to"] - s["from"] for s in mine if resolve.full(s)) / T * 100
        if tx > 72: H.append("эффекты занимают %d%% ролика, оставь больше лица с субтитрами (не больше 70%%)" % tx)
        if full > 30: H.append("карточки закрывают лицо %d%% времени, а надо не больше 25–30%%" % full)
        if mine and mine[0]["from"] > 0.5: H.append("первый кадр без эффекта: первые две секунды решают, смотрят ролик или листают")
    col = sorted({s["accent"] for s in mine if isinstance(s.get("accent"), str) and s["fx"] not in ("plate",)})
    if len(col) > 1: H.append("в ролике несколько акцентных цветов (%s), а должен быть один: поставь его в reel.json, \"accent\": \"%s\"" % (", ".join(col), col[0]))
    return S, E, H + vary.check(S)


def show(E, H):
    for x in E: print("✗ " + x)
    for x in H: print("! " + x)


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit()
    d = rm.reel_dir(sys.argv[1]); S, E, H = check(d); show(E, H)
    for s in S: print("%-5s %6.2f–%-6.2f %-9s %s" % (s["id"], s["from"], s["to"], s["fx"], " / ".join(map(str, s.get("words") or []))))
    print("\nошибок %d, предупреждений %d" % (len(E), len(H))); sys.exit(1 if E else 0)
