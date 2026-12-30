#!/usr/bin/env python3
"""doctor.py — что стоит на компьютере, чего не хватает и что с этим сделать.

  python3 tools/doctor.py          проверить всё (ничего не меняет)
  python3 tools/doctor.py --test   ещё и нажать каждую кнопку UmarbekScript во временной композиции
Смотрит и то, что уже стоит у человека: панели, расширения, сторонние эффекты. Без UmarbekScript не пустит дальше.
✓ есть, ! можно работать, но хуже, ✗ без этого не начать. Итог пишет в my-setup.json (в git не попадает).
"""
import glob, hashlib, os, platform, re, shutil, sys
import rm

SF = "https://developer.apple.com/fonts/"
PY = "https://www.python.org/downloads/release/python-31317/"                        # последний 3.13 с готовым установщиком: для более новых ещё нет части пакетов
OUT, BAD = {}, []


def say(ok, text, fix=None):
    print("%s %s" % ({True: "✓", False: "✗", None: "!"}[ok], text))
    if fix: print("    → " + fix.replace("\n", "\n      "))
    if ok is False: BAD.append(text)
    return ok


def apps():
    """установленные After Effects: [(версия-год, путь)]"""
    if rm.WIN: L = glob.glob(r"C:\Program Files\Adobe\Adobe After Effects *\Support Files\AfterFX.exe")
    else: L = [p for p in glob.glob("/Applications/Adobe After Effects */Adobe After Effects *.app") if os.path.exists(p + "/Contents/MacOS/After Effects")]   # от удалённой версии остаётся пустая папка
    return sorted((m.group(1), p) for m, p in ((re.search(r"After Effects (?:CC )?(\d{4})(?:\.app$|[\\/])", p if rm.WIN else os.path.basename(p)), p) for p in L) if m)


def app_panels(year): return (r"C:\Program Files\Adobe\Adobe After Effects %s\Support Files\Scripts\ScriptUI Panels" if rm.WIN else "/Applications/Adobe After Effects %s/Scripts/ScriptUI Panels") % year


def panels(year):
    """панели и расширения, которые стоят у человека: имена, без чтения содержимого"""
    v = str(int(year) - 2000)                                                         # 2024 → папки настроек 24.0, 24.6…
    if rm.WIN:
        A = [app_panels(year)] + glob.glob(os.path.expandvars(r"%APPDATA%\Adobe\After Effects") + "\\" + v + r".*\Scripts\ScriptUI Panels"); C = [os.path.expandvars(r"%APPDATA%\Adobe\CEP\extensions"), r"C:\Program Files (x86)\Common Files\Adobe\CEP\extensions"]
    else:
        A = [app_panels(year)] + glob.glob(os.path.expanduser("~/Library/Preferences/Adobe/After Effects/%s.*/Scripts/ScriptUI Panels" % v)); C = [os.path.expanduser("~/Library/Application Support/Adobe/CEP/extensions"), "/Library/Application Support/Adobe/CEP/extensions"]
    own = {"Create Nulls From Paths.jsx", "VR Comp Editor.jsx"}
    S = sorted({f for d in A if os.path.isdir(d) for f in os.listdir(d) if f.lower().endswith((".jsx", ".jsxbin")) and f not in own}); X = sorted({f for d in C if os.path.isdir(d) for f in os.listdir(d) if not f.startswith((".", "com.adobe", "CC_LIBRARIES"))})
    return S, X


def python_ok(v):
    """для каких версий Python есть все пакеты; на Mac с процессором Intel — до 3.13"""
    return (3, 9) <= tuple(v[:2]) <= (3, 13 if rm.MAC and platform.machine() == "x86_64" else 14)


def python_side():
    v = sys.version_info; say(v >= (3, 9), "Python %d.%d" % v[:2], None if v >= (3, 9) else "поставь Python 3.13: " + PY)
    miss = []
    for m, n in (("numpy", "numpy"), ("PIL", "Pillow"), ("imageio_ffmpeg", "imageio-ffmpeg"), ("faster_whisper", "faster-whisper")):
        try: __import__(m)
        except Exception: miss.append(n)
    hard = [m for m in miss if m in ("numpy", "Pillow")]
    if miss: say(False if hard else None, "нет пакетов Python: " + ", ".join(miss), "python3 tools/install.py   (поставит в папку .venv внутри репозитория, систему не трогает)" + ("" if python_ok(v) else ". Для Python %d.%d пакеты есть не все: install.py поищет подходящий, а не найдёт — поставь рядом 3.13: %s" % (v[0], v[1], PY)))
    else: say(True, "пакеты Python на месте: кадры, звук, распознавание речи")
    ok = "imageio-ffmpeg" not in miss or shutil.which("ffmpeg"); say(bool(ok), "ffmpeg " + ("есть" if ok else "нет"), None if ok else "python3 tools/install.py")
    free = shutil.disk_usage(rm.ROOT).free / 1e9; say(True if free > 15 else None if free > 5 else False, "свободно на диске %.0f ГБ" % free, None if free > 15 else "After Effects пишет кэш кадров на диск и может съесть десятки гигабайт. Освободи место или уменьши кэш: Settings → Media & Disk Cache")
    OUT.update(python="%d.%d" % v[:2], missing=miss, free_gb=round(free))


SEAL = os.path.join(rm.TOOLS, "files.json")
def files():
    """отпечатки файлов системы: по ним видно, что в них ничего не поменяли"""
    L = [os.path.join(d, f) for d in ("ae", "tools", "styles", "effects", "install/UmarbekScript") for f in sorted(os.listdir(os.path.join(rm.ROOT, d))) if f.endswith((".jsx", ".jsxbin", ".py", ".js", ".md", ".json")) and f != "files.json"] + ["START.md"]
    return {p.replace("\\", "/"): hashlib.sha1(open(os.path.join(rm.ROOT, p), "rb").read().replace(b"\r\n", b"\n")).hexdigest()[:12] for p in L}


def sealed():
    """копия человека: менять можно, это только подсказка, чем она отличается от оригинала"""
    a = rm.load(SEAL)
    if not a: return
    b = files(); bad = [p for p in a if a[p] != b.get(p)]; OUT["changed"] = bad
    say(True if not bad else None, "файлы системы целы" if not bad else "твоя копия отличается от оригинала: " + ", ".join(bad[:6]) + (" и ещё %d" % (len(bad) - 6) if len(bad) > 6 else ""), None if not bad else "менял сам — всё в порядке. Не менял или эффекты выходят не как на образце — скачай репозиторий заново и перенеси свои my-*")


ASK = r"""(function(){ var o = { menu: { umarbek: app.findMenuCommandId("UmarbekScript.jsxbin"), panel: app.findMenuCommandId("Umar_ReelsPro_lite.jsx") }, ae: app.version, lang: app.isoLanguage, project: app.project.file ? app.project.file.fsName : null, unsaved: app.project.dirty, comp: app.project.activeItem ? app.project.activeItem.name : null,
  write: app.preferences.getPrefAsLong("Main Pref Section", "Pref_SCRIPTING_FILE_NETWORK_SECURITY") == 1, fx: [], fonts: {}, umarbek: null }, i, e, f;
  for (i = 0; i < app.effects.length; i++) { e = app.effects[i]; if (e.category && !/^(ADBE|CC |CS |APC|CINEMA|Keylight|SYNTHAP|EXtractoR|ISL|mocha|VISINF)/.test(e.matchName) && !/^(CC |VR |Cryptomatte|IDentifier|EXtractoR)/.test(e.displayName)) o.fx.push(e.displayName); }
  %s
  RM.F = { main: null, script: null }; try { RM.fonts({}); o.fonts.main = RM.F.main.id; o.fonts.script = RM.F.script ? RM.F.script.ps : null; } catch (x) { o.fonts.error = String(x); }
  try { RM.umarbek(); o.umarbek = true; } catch (x2) { o.umarbek = String(x2.message || x2); }
  return o; })();"""

TEST = r"""(function(){ %s
  var was = app.project.activeItem, c = app.project.items.addComp("UR · проверка", 1080, 1920, 1, 4, 30), i, l, bad = [], good = [], b, f; c.openInViewer(); RM.init(c, { root: %s });
  for (i = 0; i < RM.BUTTONS.length; i++) { b = RM.BUTTONS[i]; if (b === "fade on") continue; l = RM.text("проверка слов", { font: "Semibold", size: 80, x: 540, y: 200 + i * 130, from: 0.2, to: 4 }); try { if (!/bounce/.test(b)) RM.press(l, b, 0.6, "out"); RM.press(l, b, 1); good.push(b); } catch (e) { bad.push(b + ": " + (e.message || e)); } }
  c.remove(); if (was instanceof CompItem) was.openInViewer(); return { good: good, bad: bad }; })();"""


def ae_side(test):
    import ae
    A = apps(); OUT["installed"] = [a for a, _ in A]
    if not A: return say(False, "After Effects не найден", "поставь через Creative Cloud. Нужна версия 2024 или новее")
    say(True, "установлен After Effects: " + ", ".join(a for a, _ in A))
    if not rm.WIN:
        P = ae.pids()
        if not P: return say(False, "After Effects закрыт", "открой After Effects и проект, потом запусти проверку ещё раз")
        if len(P) > 1 and not os.environ.get("AE_PID"): return say(False, "открыто несколько After Effects: %s" % ", ".join(str(p) for p, _ in P), "закрой лишний и повтори")
    r = ae.run_code(ASK.replace("%s", ae.LIB), timeout=120)
    if not r.get("ok"): return say(False, "After Effects не выполняет команды: %s" % r.get("error"), "включи Settings → Scripting & Expressions → Allow Scripts to Write Files and Access Network")
    o = r["result"]; OUT.update(ae=o["ae"], lang=o["lang"], fonts=o["fonts"], effects_3rd=o["fx"]); v = tuple(int(x) for x in re.findall(r"\d+", o["ae"])[:2])
    say(True if v >= (24, 3) else None if v >= (22, 0) else False, "запущен After Effects %s, команды проходят" % o["ae"], None if v >= (24, 3) else "всё соберётся, но пробелы между словами будут чуть уже, чем на образце. Обнови 2024 до 24.6: Creative Cloud → Updates" if v >= (24, 0) else "система сделана для After Effects 2024 и новее, на этой версии её не проверяли. Поставь 2024 или новее через Creative Cloud")
    say(bool(o["write"]), "скриптам %s писать файлы" % ("разрешено" if o["write"] else "запрещено"), None if o["write"] else "Settings → Scripting & Expressions → включи Allow Scripts to Write Files and Access Network")
    say(o["umarbek"] is True, "UmarbekScript %s" % ("отвечает, все 12 кнопок на месте" if o["umarbek"] is True else "не работает: %s" % o["umarbek"]), None if o["umarbek"] is True else "python3 tools/install.py, потом перезапусти After Effects")
    m, s = o["fonts"].get("main"), o["fonts"].get("script")
    if not m: say(False, "нет ни одного подходящего шрифта", "python3 tools/install.py поставит похожий Inter Display. Точно как на образце: SF Pro, %s" % SF)
    else: say(True if m == "SF Pro Display" else None, "основной шрифт: " + m, None if m == "SF Pro Display" else ("точно как на образце будет с SF Pro: скачай %s, открой, поставь, перезапусти After Effects" % SF if rm.MAC else "SF Pro Apple раздаёт только для Mac. На Windows лучшая замена — Inter Display: python3 tools/install.py") if m != "Inter Display" or rm.MAC else None)
    say(True if s else None, "рукописный шрифт: " + (s or "нет, слово встанет курсивом основного"), None if s else "python3 tools/install.py поставит его из репозитория (install/fonts, бесплатный, с русскими буквами)")
    S, X = panels(2000 + v[0]); OUT.update(panels=S, extensions=X, umarbek=o["umarbek"] is True)
    for name, key in (("UmarbekScript", "umarbek"), ("Umar_ReelsPro_lite", "panel")):
        inst = any(f.lower().startswith(name.lower() + ".") for f in S); live = bool(o["menu"][key]); OUT[key + "_panel"] = live
        say(True if live else None if inst else False, "панель %s %s" % (name, "стоит, меню Window" if live else "скопирована, но After Effects её ещё не видит" if inst else "не стоит"), None if live else "сохрани проект, закрой и открой After Effects" if inst else "она лежит в репозитории: python3 tools/install.py, потом перезапусти After Effects")
    print("  другие панели: %s\n  сторонние эффекты: %s" % (", ".join(x for x in S + X if not x.lower().startswith(("umarbekscript", "umar_reelspro_lite"))) or "нет", ", ".join(o["fx"][:30]) or "нет"))
    print("  проект: %s%s, открыта композиция: %s" % (o["project"] or "ни разу не сохранён", ", есть несохранённое" if o["unsaved"] else "", o["comp"] or "нет"))
    if test and o["umarbek"] is True:
        t = ae.js(TEST.replace("%s", ae.LIB, 1).replace("%s", ae.jstr(rm.ROOT), 1), timeout=300); say(not t["bad"], "проба кнопок: работают %d из %d нужных (двенадцатая, fade on, красит текст в синий, система её не нажимает)" % (len(t["good"]), len(t["good"]) + len(t["bad"])), "\n".join(t["bad"]) or None)


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv: print(__doc__); sys.exit()
    if "--seal" in sys.argv: rm.save(SEAL, files()); print("отпечатки записаны"); sys.exit()   # только для автора системы, перед выкладкой
    print("%s %s\n" % ("macOS" if rm.MAC else platform.system(), platform.mac_ver()[0] or platform.release())); OUT["os"] = "%s %s" % (platform.system(), platform.release())
    python_side(); sealed(); ae_side("--test" in sys.argv); OUT["ready"] = not BAD; rm.save(os.path.join(rm.ROOT, "my-setup.json"), OUT)
    print("\n" + ("Можно работать. Дальше: python3 tools/scan.py" if not BAD else "Пока нельзя: исправь %d ✗ сверху и запусти ещё раз" % len(BAD))); sys.exit(0 if not BAD else 1)
