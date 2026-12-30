#!/usr/bin/env python3
"""catalog.py — собрать effects/CATALOG.md из effects.json. Нужен, только если поправил описание.

  python3 tools/catalog.py
"""
import json, os, sys
import rm

GROUPS = [("calm", "Спокойный стиль", "Сняты с ролика `references/r08-calm.mp4`."), ("modern", "Дополнительные", "Образцы собраны этой же системой на живой съёмке."), ("any", "Вставка", "Живое видео или запись экрана вместо лица.")]
COMMON = """Вот что можно добавить любой сцене:

| Поле | Что делает |
|---|---|
| `"say": ["2 с половиной", null]` | как это сказано, если на экране написано иначе. `null` — так же, как написано |
| `"from": 12.4`, `"to": 14.0` | занять только часть плана, в секундах ролика |
| `"y": 1200` | поставить ниже или выше, 0 — верх кадра, 1920 — низ. Обычно не нужно: от лица слова уходят сами |
| `"tail": true` | слова сцены стоят, а остальная речь плана бежит под ними мелкой строкой |
| `"look": "dim"` | притемнить съёмку под словами. Ещё есть `"blur"` (размыть) и `"bw"` (чёрно-белая) |
| `"accent": "orange"` | цвет этой сцены. Лучше один на весь ролик, в самом верху `reel.json` |
| `"emoji": "🔥"` | один значок рядом со словами |
"""


def one(k, c, proof):
    ref = c.get("ref"); o = ["### `%s` · %s" % (k, c["name"]), "", "**Когда:** %s." % c["when"].rstrip(".") if c.get("when") else "", ""]
    n = [x for x in c["slots"] if not x.get("opt")]; o.append("**Слова по порядку** (от %.1f с):" % c["min"]); o.append("")
    for i, x in enumerate(c["slots"]): o.append("%d. %s, до %d букв%s%s" % (i + 1, x["name"], x["max"], ", одно слово" if x.get("one") else "", ", можно без него" if x.get("opt") else ""))
    if c.get("extra"): o += ["", "**Можно добавить:** " + "; ".join("`%s` — %s" % q for q in c["extra"].items()) + "."]
    e = dict(c.get("example") or {}); s = {"plan": 1, "fx": k}; s.update(e)
    if s.get("tail") is False: s.pop("tail")
    o += ["", "```json", json.dumps(s, ensure_ascii=False), "```"]
    if ref: o += ["Смотри в ролике: `%s`, %s с." % ({"r08": "references/r08-calm.mp4"}.get(ref, ref), "–".join("%.1f" % c["t"][i] for i in (0, -1)))]
    if c.get("differs"): o += ["", c["differs"] + "."]
    if os.path.exists(os.path.join(rm.ROOT, "effects", "proof", k + ".jpg")): o += ["", "![%s](%s/%s.jpg)" % (c["name"], proof, k)]
    elif rm.strip_of(k): o += ["", "![%s](../%s)" % (c["name"], rm.rel(rm.strip_of(k)).replace(os.sep, "/"))]
    return "\n".join(x for x in o if x is not None) + "\n"


def main():
    C = json.load(open(os.path.join(rm.ROOT, "effects", "effects.json"), encoding="utf-8"))
    o = ["# Каталог эффектов: %d штук" % len(C), "", "Файл собран командой `python3 tools/catalog.py`, руками не правится.", "", "На каждой картинке сверху образец, снизу то, что собрала система. Четыре кадра: начало, середина, почти всё, встало.", "", "## Выбери по смыслу фразы", "", "| Эффект | Когда | Слов | От, с |", "|---|---|---|---|"]
    for g, name, _ in GROUPS:
        for k, c in C.items():
            if c["style"] != g or k == "subs": continue
            a = len([x for x in c["slots"] if not x.get("opt")]); b = len(c["slots"]); o.append("| [`%s` %s](#%s) | %s | %s | %.1f |" % (k, c["name"], (k + "--" + c["name"].lower().replace(" ", "-")).replace("«", "").replace("»", ""), c["when"], a if a == b else "%d–%d" % (a, b), c["min"]))
    o += ["", COMMON]
    for g, name, about in GROUPS:
        o += ["## " + name, "", about, ""]
        for k, c in C.items():
            if c["style"] == g: o.append(one(k, c, "proof"))
    open(os.path.join(rm.ROOT, "effects", "CATALOG.md"), "w", encoding="utf-8").write("\n".join(o)); print("effects/CATALOG.md: %d эффектов" % len(C))


if __name__ == "__main__":
    if len(sys.argv) > 1: print(__doc__)
    else: main()
