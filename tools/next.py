#!/usr/bin/env python3
"""next.py — что делать дальше. Не даёт перескочить проверку.

  python3 tools/next.py имя                                   следующий шаг
  python3 tools/next.py имя --ok s01 "что именно совпало"     картинку посмотрел, совпало
  python3 tools/next.py имя --fix s03 "что не так"            не совпало: запомнить и исправить
Вердикт привязан к содержанию сцены: поменялась сцена — смотри заново.
"""
import os, sys
import rm, check, resolve


def note(fx):
    """чем сборка нарочно отличается от образца"""
    t = (rm.catalog().get(fx) or {}).get("differs"); return ". " + t if t else ""


def state(d):
    """→ (что дальше, готово ли)"""
    n = os.path.basename(d); S, E, H = check.check(d)
    if E:
        check.show(E, []); return "исправь план: reels/%s/reel.json (речь по планам: reels/%s/plan.txt, эффекты: effects/CATALOG.md)" % (n, n), False
    B = rm.load(os.path.join(d, "built.json")); now = {s["id"]: resolve.key(s) for s in S}
    if not B: return "собери: python3 tools/build.py %s" % n, False
    old = [k for k in now if B["scenes"].get(k) != now[k]] + [k for k in B["scenes"] if k not in now]
    if not old and B.get("base") not in (None, resolve.base(rm.load(os.path.join(d, "reel.json")))): return "поменялись общие настройки ролика. Собери заново: python3 tools/build.py %s" % n, False
    if old: return "план поменялся после сборки (%s). Собери заново: python3 tools/build.py %s" % (", ".join(old), n), False
    V = rm.load(os.path.join(d, "review.json"), {}); by = {s["id"]: s for s in S}; look = [k for k in B["look"] if k in now]
    fix = [(k, V[now[k]]["why"]) for k in look if now[k] in V and not V[now[k]]["ok"]]; left = [k for k in look if now[k] not in V]
    if fix:
        for k, w in fix: print("✗ %s: %s" % (k, w))
        return "исправь эти сцены в reels/%s/reel.json и собери заново: python3 tools/build.py %s --only %s" % (n, n, ",".join(k for k, _ in fix)), False
    if left:
        k = left[0]; s = by[k]; mv = "\n  ! движение и место тут нарочно не как на образце: %s%s. Сверяй размер, шрифт и мягкость, а не направление" % (s.get("move") or "как есть", ", слова " + {"left": "слева", "right": "справа"}[s["side"]] if s.get("side") in ("left", "right") else "") if s.get("move") or s.get("side") else ""
        return ("осталось посмотреть: %s\nОткрой картинку reels/%s/check/%s.jpg (%s, «%s»). Сверху образец, снизу наш кадр. Сверь:\n"
                "  1. размер и место: слова занимают столько же кадра, ничего не вылезло за край и не слиплось\n"
                "  2. мягкость: слово появляется размытым и по частям, на последнем кадре стоит чётко\n"
                "  3. шрифт, цвет и тень такие же%s\n"
                "  4. ни одна буква не лежит на губах, подбородке и глазах. Лежит — добавь сцене \"y\" побольше\n"
                "  5. смысл: крупно стоит главное слово фразы\n"
                "Совпало:    python3 tools/next.py %s --ok %s \"что именно совпало\"\n"
                "Не совпало: python3 tools/next.py %s --fix %s \"что не так\"") % (", ".join(left), n, k, s["fx"], " / ".join(map(str, s.get("words") or [])), note(s["fx"]) + mv, n, k, n, k), False
    if not V.get("sheet:" + resolve.key({"s": now}), {}).get("ok"):
        return ("все сцены сверены. Теперь ролик целиком: открой reels/%s/check/sheet.jpg. Представь, что видишь его впервые: сцены разные, текст стоит чисто, лица больше, чем карточек?\n"
                "Да: python3 tools/next.py %s --ok sheet \"как смотрится ролик целиком\"") % (n, n), False
    return ("готово. Покажи человеку reels/%s/check/sheet.jpg, попроси включить ролик в After Effects и назвать правки.\n"
            "Каждую правку запиши: python3 tools/note.py \"что не понравилось → как надо\"\nРендер только по его просьбе: python3 tools/final.py %s ролик.mp4") % (n, n), True


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    d = rm.reel_dir(a[0]); f = os.path.join(d, "review.json"); V = rm.load(f, {})
    for flag in ("--ok", "--fix"):
        if flag not in a: continue
        i = a.index(flag); k = a[i + 1] if len(a) > i + 1 else ""; why = a[i + 2] if len(a) > i + 2 else ""
        if len(why.strip()) < 15: rm.die("напиши словами, что увидел на картинке (хотя бы 15 знаков). Не открывал картинку — открой")
        S = resolve.build(rm.load(os.path.join(d, "reel.json")), rm.load(os.path.join(d, "words.json"), []))[0]; now = {s["id"]: resolve.key(s) for s in S}
        if k == "sheet": V["sheet:" + resolve.key({"s": now})] = {"ok": flag == "--ok", "why": why}
        elif k not in now: rm.die("нет сцены «%s»" % k)
        elif not os.path.exists(os.path.join(d, "check", k + ".jpg")): rm.die("нет картинки check/%s.jpg: сначала собери" % k)
        else: V[now[k]] = {"ok": flag == "--ok", "why": why, "id": k}
        rm.save(f, V)
    print(state(d)[0])


if __name__ == "__main__": main(sys.argv[1:])
