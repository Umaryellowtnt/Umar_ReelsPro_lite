#!/usr/bin/env python3
"""learn.py — изучить образец до первого ролика: посмотреть, ответить, повторить три эффекта один в один.

  python3 tools/learn.py calm                              что открыть и на что ответить
  python3 tools/learn.py calm --answers "ответ 1" "ответ 2" "ответ 3" "ответ 4"
  python3 tools/learn.py calm --ok rule "что совпало"      сверил свою сборку с образцом
  python3 tools/learn.py calm --fix rule "что не так"      не совпало: собрать заново и смотреть снова
Делается один раз на компьютере. Без этого new.py не начнёт ролик: стиль нельзя угадать, его надо увидеть.
"""
import datetime, os, re, sys
import rm

F = os.path.join(rm.ROOT, "my-study.json")
LESSON = {
    "calm": {"see": ["references/sheets/r08_1.jpg", "references/sheets/r08_2.jpg"], "video": "references/r08-calm.mp4", "read": "styles/calm.md", "fx": ["rule", "number", "plate"], "ask": [
        ("Какое слово в самом первом титре написано рукописным?", r"час"),
        ("Какого цвета самое крупное слово в титре «правило экономит время»?", r"зел"),
        ("До какого числа добегает счётчик на белой карточке со столбиками?", r"20"),
        ("Что стоит по бокам от лица ближе к концу ролика, рядом с числом 12?", r"слов|назван|анимац|scale|bounce|word|char")]},
}


def done(st): return bool((rm.load(F, {}).get(st) or {}).get("done"))


def show(st):
    L = LESSON[st]; S = rm.load(F, {}).get(st) or {}; C = rm.catalog()
    if S.get("done"): print("стиль уже изучен %s. Дальше: python3 tools/new.py имя" % S["done"]); return
    if not S.get("answers"):
        print("1. Прочитай %s.\n2. Открой картинками: %s. Это ролик целиком, кадр каждые полсекунды.\n   Умеешь смотреть видео — открой %s.\n3. Ответь по картинкам, не по догадке:" % (L["read"], ", ".join(L["see"]), L["video"]))
        for i, (q, _) in enumerate(L["ask"]): print("   %d) %s" % (i + 1, q))
        print("\npython3 tools/learn.py %s --answers %s" % (st, " ".join('"ответ %d"' % (i + 1) for i in range(len(L["ask"]))))); return
    ok = S.get("ok") or {}; left = [k for k in L["fx"] if k not in ok]
    if left:
        k = left[0]; print("Повторить один в один: осталось %s.\nОткрой effect-check/gallery/%s.jpg (%s): сверху образец, снизу то, что собралось на этом компьютере.\nСверь размер, место, шрифт, цвет, мягкость появления.%s\nСовпало:    python3 tools/learn.py %s --ok %s \"что именно совпало\"\nНе совпало: python3 tools/learn.py %s --fix %s \"что не так\"" % (", ".join(left), k, C[k]["name"], " " + C[k]["differs"] + "." if C[k].get("differs") else "", st, k, st, k))


def build(L):
    import gallery
    gallery.main(list(L))


def main(a):
    if not a or a[0] not in LESSON: print(__doc__); return
    rm.ready(); st = a[0]; L = LESSON[st]; D = rm.load(F, {}); S = D.setdefault(st, {})
    if "--answers" in a:
        A = a[a.index("--answers") + 1:]
        if len(A) < len(L["ask"]): rm.die("нужно ответов: %d, а пришло %d" % (len(L["ask"]), len(A)))
        bad = [i + 1 for i, (x, (q, r)) in enumerate(zip(A, L["ask"])) if not re.search(r, x.lower())]
        if bad: rm.die("не сходится с роликом: %s. Открой картинку ещё раз и посмотри, не угадывай" % ", ".join("вопрос %d" % n for n in bad))
        S["answers"] = A; rm.save(F, D); print("Верно. Собираю три эффекта, чтобы сравнить с образцом…\n", flush=True); build(L["fx"]); print("")
    for flag in ("--ok", "--fix"):
        if flag not in a: continue
        i = a.index(flag); k = a[i + 1] if len(a) > i + 1 else ""; why = a[i + 2] if len(a) > i + 2 else ""
        if k not in L["fx"]: rm.die("в этом уроке эффекты: " + ", ".join(L["fx"]))
        if not S.get("answers"): rm.die("сначала ответы: python3 tools/learn.py " + st)
        if len(why.strip()) < 15: rm.die("напиши словами, что увидел на картинке (хотя бы 15 знаков)")
        if not os.path.exists(os.path.join(rm.ROOT, "effect-check", "gallery", k + ".jpg")): rm.die("нет картинки: python3 tools/gallery.py " + k)
        if flag == "--fix":
            S.setdefault("ok", {}).pop(k, None); rm.save(F, D); print("Записал: %s. Чаще всего причина в шрифте или кнопках: python3 tools/doctor.py --test. Собираю %s ещё раз…\n" % (why, k), flush=True); build([k]); print("")
        else: S.setdefault("ok", {})[k] = why; rm.save(F, D)
    if S.get("answers") and all(k in (S.get("ok") or {}) for k in L["fx"]) and not S.get("done"): S["done"] = datetime.date.today().strftime("%d.%m.%Y"); rm.save(F, D)
    show(st)


if __name__ == "__main__": main(sys.argv[1:])
