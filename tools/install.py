#!/usr/bin/env python3
"""install.py — поставить то, чего не хватает. Ничего не качает без спроса.

  python3 tools/install.py         показать, чего нет и что будет скачано; спросить
  python3 tools/install.py --yes   человек согласен, ставь
Что делает: пакеты Python — в папку .venv внутри репозитория; панели UmarbekScript и «Umar_ReelsPro_lite» — в папку скриптов After Effects;
рукописный шрифт из install/fonts — в шрифты человека; нет SF Pro — похожий Inter Display (бесплатный, с официального GitHub).
Пароль администратора не нужен.
"""
import os
os.environ["RM_VENV"] = "1"                                                          # сам установщик работает системным Python
import glob, io, platform, re, shutil, subprocess, sys, urllib.request, zipfile
import rm, doctor

INTER = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
CUTS = ["Light", "Regular", "Medium", "SemiBold", "Bold"]
SRC = os.path.join(rm.ROOT, "install", "UmarbekScript")
NEED = [("numpy", "numpy"), ("PIL", "Pillow"), ("imageio_ffmpeg", "imageio-ffmpeg"), ("faster_whisper", "faster-whisper")]


def candidates():
    """где ещё на компьютере может лежать Python"""
    for n in (13, 12, 11, 10, 14, 9):
        if rm.WIN: yield ["py", "-3.%d" % n]; continue
        for p in ("/Library/Frameworks/Python.framework/Versions/3.%d/bin/python3.%d" % (n, n), "/opt/homebrew/bin/python3.%d" % n, "/usr/local/bin/python3.%d" % n, shutil.which("python3.%d" % n) or ""):
            if p and os.path.exists(p): yield [p]
    # системный Python на Mac: трогаем, только если он правда стоит, иначе выскочит окно с установкой
    if rm.MAC and os.path.exists("/usr/bin/python3") and not subprocess.call(["/usr/bin/xcode-select", "-p"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL): yield ["/usr/bin/python3"]


def pick():
    """каким Python делать .venv: этим, а если для него ещё нет пакетов — подходящим из тех, что уже стоят"""
    if doctor.python_ok(sys.version_info): return sys.executable
    for c in candidates():
        try: r = subprocess.run(c + ["-c", "import sys, venv, ensurepip; print(sys.version_info[0], sys.version_info[1]); print(sys.executable)"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
        except Exception: continue
        o = r.stdout.decode("utf-8", "replace").split("\n")
        if r.returncode == 0 and len(o) > 1 and doctor.python_ok(tuple(int(x) for x in o[0].split())): return o[1].strip()
    rm.die("для Python %d.%d ещё нет пакета распознавания речи. Поставь рядом Python 3.13: %s (старый удалять не надо) и повтори эту команду" % (sys.version_info[0], sys.version_info[1], doctor.PY))


def pip(py, *a): return subprocess.call([py, "-m", "pip", "install", "--quiet", "--disable-pip-version-check"] + list(a))


def packages():
    v = os.path.join(rm.ROOT, ".venv")
    if not os.path.exists(rm._V): subprocess.check_call([pick(), "-m", "venv", v])
    pip(rm._V, "--upgrade", "pip")
    if not pip(rm._V, "--prefer-binary", "-r", os.path.join(rm.ROOT, "requirements.txt")): print("✓ пакеты Python в .venv"); return
    # хотя бы без распознавания речи: ролик соберётся, если дать готовые субтитры
    L = [x for x in open(os.path.join(rm.ROOT, "requirements.txt"), encoding="utf-8").read().split("\n") if x[:5].lower() in ("numpy", "pillo", "image")]
    if pip(rm._V, "--prefer-binary", *L): rm.die("пакеты не встали. Проверь интернет. Не помогло — удали папку .venv, поставь Python 3.13 (%s) и повтори" % doctor.PY)
    print("! пакеты стоят, кроме распознавания речи. Поставь Python 3.13 (%s), удали папку .venv и повтори, или давай готовые субтитры: words.py имя --srt файл.srt" % doctor.PY)


def missing():
    """каких пакетов нет там, откуда будут работать инструменты"""
    py = rm._V if os.path.exists(rm._V) else sys.executable
    return [n for m, n in NEED if subprocess.run([py, "-c", "import " + m], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode]


def panel_dirs():
    """[(год, папка панелей)] для каждой установленной версии After Effects: туда можно писать без пароля"""
    if rm.WIN: base = glob.glob(os.path.expandvars(r"%APPDATA%\Adobe\After Effects\*"))
    else: base = glob.glob(os.path.expanduser("~/Library/Preferences/Adobe/After Effects/*"))
    Y = {int(y) for y, _ in doctor.apps()}; D = [(2000 + int(os.path.basename(b).split(".")[0]), os.path.join(b, "Scripts", "ScriptUI Panels")) for b in sorted(base) if re.match(r"\d\d\.\d", os.path.basename(b))]
    return [(y, d) for y, d in D if y >= 2022 and (not Y or y in Y)]


def has_umarbek(y, d): return any(f.lower().startswith("umarbekscript") for p in (doctor.app_panels(y), d) if os.path.isdir(p) for f in os.listdir(p))
def has_panel(): D = panel_dirs(); return bool(D) and all(has_umarbek(y, d) for y, d in D)


def fonts_dir(): return os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Windows\Fonts") if rm.WIN else os.path.expanduser("~/Library/Fonts")
def has_font(*names):
    return any(glob.glob(os.path.join(d, n)) for d in (fonts_dir(), "/Library/Fonts", r"C:\Windows\Fonts") for n in names)
def has_script(): return has_font("GreatVibesCyrillic*", "GoodVibesPro*", "GoodVibesCyr*")
def has_main(): return has_font("SF-Pro-Display*", "SFProDisplay*", "InterDisplay-*")


def put_font(name, data):
    """шрифт в папку человека; на Windows ещё и запись, чтобы программы его увидели"""
    if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"): raise ValueError("это не шрифт: " + name)
    d = fonts_dir(); os.makedirs(d, exist_ok=True); f = os.path.join(d, name); open(f, "wb").write(data)
    if rm.WIN:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows NT\CurrentVersion\Fonts") as k: winreg.SetValueEx(k, os.path.splitext(name)[0] + " (TrueType)", 0, winreg.REG_SZ, f)
    return f


LOADER = '// Панель «Umar_ReelsPro_lite»: открывает ae/panel.jsx из репозитория. Перенёс папку репозитория — запусти tools/install.py ещё раз\n(function (host) { var f = new File("%s"); if (!f.exists) { alert("Не нашёл репозиторий: " + f.fsName + "\\nЗапусти tools/install.py ещё раз"); return; } $.global.RM_HOST = host; $.evalFile(f); })(this);\n'


def fetch(url):
    """скачать файл; у свежего Python с python.org нет сертификатов — тогда через curl, он есть и на Mac, и на Windows"""
    try: return urllib.request.urlopen(url, timeout=120).read()
    except Exception:
        r = subprocess.run(["curl", "-sSfL", "--max-time", "600", url], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode: raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or "нет сети")
        return r.stdout


def put_panels():
    n = 0
    for y, d in panel_dirs():
        have = has_umarbek(y, d)                                                      # UmarbekScript уже стоит — второй раз не кладём, иначе в меню будет две панели
        os.makedirs(d if have else os.path.join(d, "ico"), exist_ok=True)
        if not have:
            shutil.copy2(os.path.join(SRC, "UmarbekScript.jsxbin"), d)
            for f in glob.glob(os.path.join(SRC, "ico", "*.png")): shutil.copy2(f, os.path.join(d, "ico"))
        open(os.path.join(d, "Umar_ReelsPro_lite.jsx"), "wb").write(b"\xef\xbb\xbf" + (LOADER % os.path.join(rm.ROOT, "ae", "panel.jsx").replace("\\", "/").replace('"', '\\"')).encode("utf-8")); n += 1; print("✓ After Effects %d: панели лежат в %s" % (y, d))
    if not n: print("! папки настроек After Effects нет: открой After Effects один раз и повтори, или положи install/UmarbekScript руками (install/INSTALL.md)")
    return n


def main(a):
    if "-h" in a or "--help" in a: print(__doc__); return
    P, plan, get = missing(), [("" if has_panel() else "панель UmarbekScript и ") + "панель «Umar_ReelsPro_lite»: из репозитория"], []
    if not has_script(): plan.append("рукописный шрифт Great Vibes Cyrillic: из репозитория, лицензия OFL")
    if P: get.append("пакеты Python: %s. Около %d МБ с pypi.org, лягут в .venv" % (", ".join(P), 150 if rm.WIN else 100))
    if not has_main(): get.append("шрифт Inter Display вместо SF Pro. 34 МБ с github.com/rsms/inter, лицензия OFL")
    if not rm.has_speech(): get.append("модель распознавания речи. Около 480 МБ с huggingface.co, скачается сама при первой расшифровке; не нужна, если есть субтитры .srt")
    print("Поставлю:\n  " + "\n  ".join(plan) + ("\nСкачаю:\n  " + "\n  ".join(get) if get else "\nКачать нечего"))
    if "--yes" not in a:
        if not sys.stdin.isatty(): print("\nПокажи этот список человеку и спроси, можно ли. Согласен — запусти: python3 tools/install.py --yes"); sys.exit(2)
        if input("\nСтавим? (да/нет) ").strip().lower() not in ("да", "д", "y", "yes"): print("ничего не менял"); return
    print("")
    if P: packages()
    put_panels()
    if not has_script():
        try: print("✓ рукописный шрифт: " + put_font("GreatVibesCyrillic-Regular.ttf", open(os.path.join(rm.ROOT, "install", "fonts", "GreatVibesCyrillic-Regular.ttf"), "rb").read()))
        except Exception as e: print("! шрифт не встал сам (%s): открой install/fonts/GreatVibesCyrillic-Regular.ttf двойным щелчком и нажми «Установить»" % e)
    if not has_main():
        try:
            print("качаю Inter Display…", flush=True); z = zipfile.ZipFile(io.BytesIO(fetch(INTER)))
            for c in CUTS:
                for n in (c, "Italic" if c == "Regular" else c + "Italic"): put_font("InterDisplay-%s.ttf" % n, z.read("extras/ttf/InterDisplay-%s.ttf" % n))
            print("✓ шрифт Inter Display: 10 начертаний в " + fonts_dir())
        except Exception as e: print("! Inter не поставился (%s). Возьми сам: https://rsms.me/inter/" % e)
    print("\nПерезапусти After Effects: панели появятся внизу меню Window. Потом: python3 tools/doctor.py")
    if rm.MAC and not has_font("SF-Pro-Display*"): print("Хочешь точно как на образце — поставь SF Pro от Apple: %s (скачай SF Pro, открой, поставь). Система сама перейдёт на него" % doctor.SF)


if __name__ == "__main__": main(sys.argv[1:])
