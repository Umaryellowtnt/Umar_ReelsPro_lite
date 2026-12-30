#!/usr/bin/env python3
"""final.py — рендер готового ролика и проверка файла. Только когда человек сам попросил и все сцены сверены.

  python3 tools/final.py имя ролик.mp4

Рендер идёт несколько минут. Если команду оборвали, запусти её ещё раз с тем же именем: она дождётся After Effects и проверит файл.
"""
import hashlib, os, shutil, subprocess, sys
import rm, ae, next as gate, resolve


def lost(d, out, fps):
    """сцены, которые в готовом файле выглядят не так, как на сверенных кадрах: пропали, сдвинулись, сменили слова"""
    import numpy as np
    from PIL import Image
    L = {k: v for k, v in (rm.load(os.path.join(d, "built.json"), {}).get("last") or {}).items() if v.get("area") and os.path.exists(os.path.join(d, "check", "last", k + ".jpg"))}; bad = []
    for k, m in zip(L, rm.grab(out, [(int(v["t"] * fps + 0.001) - 0.25) / fps for v in L.values()], 360)):
        if m is None: bad.append(k); continue
        a = np.asarray(Image.open(os.path.join(d, "check", "last", k + ".jpg")).convert("RGB").resize(m.size)).astype(int); q = min(m.width / 1080, m.height / 1920); ox, oy = (m.width - 1080 * q) / 2, (m.height - 1920 * q) / 2
        x0, y0, x1, y1 = [int(max(0, v)) for v in (ox + L[k]["area"][0] * q, oy + L[k]["area"][1] * q, ox + L[k]["area"][2] * q + 1, oy + L[k]["area"][3] * q + 1)]
        D = abs(a - np.asarray(m).astype(int)).max(2)[y0:y1, x0:x1]
        if os.environ.get("RM_DEBUG"): print("  %s отличие %.2f%%" % (k, 100 * float((D > 60).mean()) if D.size else 0))
        if D.size and float((D > 60).mean()) > 0.03: bad.append(k)
    return bad


def main(a):
    if len(a) < 2 or a[0].startswith("-"): print(__doc__); return
    d = rm.reel_dir(a[0]); out = os.path.abspath(os.path.expanduser(a[1])); todo, ready = gate.state(d)
    if not ready: rm.die("рано рендерить. Сначала:\n" + todo)
    if not out.lower().endswith((".mp4", ".mov")): rm.die("файл должен кончаться на .mp4")
    R = rm.load(os.path.join(d, "reel.json")); mark = os.path.join(d, "check", "render.json"); sig = hashlib.md5(open(os.path.join(d, "reel.json"), "rb").read()).hexdigest(); mine = rm.load(mark) if os.path.exists(mark) else {}
    if os.path.exists(out) and (mine.get("out") != out or mine.get("reel") != sig): rm.die("такой файл уже есть: %s. Дай другое имя, старый не трогаю" % out)
    going = os.path.exists(out)                                                       # этот же рендер уже начинали: не рендерить второй раз, а дождаться и проверить
    dur = R["cuts"][-1]; free = shutil.disk_usage(os.path.dirname(out) or ".").free / 1e9
    if free < 5: rm.die("на диске %.1f ГБ, для рендера мало. Освободи место" % free)
    sc = rm.load(os.path.join(d, "scan.json"), {}); need = 2 + dur * sc.get("fps", 30) * sc.get("w", 2160) * sc.get("h", 3840) / 1e9
    if free < need: print("! на диске %.0f ГБ, а кэш рендера займёт около %.0f ГБ. Место кончится — очисти его в After Effects: Settings → Media & Disk Cache → Empty Disk Cache" % (free, need))
    if going: print("этот рендер уже начат. Дожидаюсь After Effects и проверяю файл…", flush=True); ae.js("1")
    else:
        ae.alive(); print("рендерю «%s» в %s, это несколько минут…" % (R["comp"], out), flush=True); rm.save(mark, {"out": out, "reel": sig}); ae.main(["render", R["comp"], out])
    if not os.path.exists(out): rm.die("After Effects не создал файл")
    w, h, fps, got, snd = rm.probe(out); bad = []
    if abs(got - dur) > 0.3: bad.append("длина %.2f с вместо %.2f с" % (got, dur))
    if not snd: bad.append("нет звука")
    black = subprocess.run([rm.ffmpeg(), "-hide_banner", "-i", out, "-vf", "blackdetect=d=0.05:pix_th=0.03", "-an", "-f", "null", "-"], stderr=subprocess.PIPE).stderr.decode("utf-8", "replace"); black = [x.split("black_start:")[1].split()[0] for x in black.splitlines() if "black_start:" in x]
    if black: bad.append("чёрные кадры на " + ", ".join(black[:5]) + " с")
    no = lost(d, out, fps)
    from PIL import Image
    P = resolve.plans(R); ts = [(x + y) / 2 for x, y in P]; ims = [rm.label(m, "%.1f" % t) for t, m in zip(ts, rm.grab(out, ts, 260)) if m]; n = 8
    o = Image.new("RGB", (min(n, len(ims)) * 264, -(-len(ims) // n) * (ims[0].height + 4)))
    for i, m in enumerate(ims): o.paste(m, (i % n * 264, i // n * (m.height + 4)))
    f = os.path.join(d, "check", "final.jpg"); o.save(f, quality=86); print("%dx%d, %.2f к/с, %.1f с, %.0f МБ, звук %s" % (w, h, fps, got, os.path.getsize(out) / 1e6, "есть" if snd else "НЕТ"))
    for x in bad: print("✗ " + x)
    if no: print("! в файле не так, как на сверенных кадрах: %s. Человек менял их руками — всё верно. Не менял — собери их заново (build.py %s --only %s) и отрендери под другим именем" % (", ".join(no), a[0], ",".join(no)))
    if not ae.alive(True): print("! After Effects устал от рендера и больше не отдаёт кадры. На ролик это не влияет. Перед следующей работой сохрани проект, закрой и открой After Effects")
    print("смотри: %s — кадры готового файла. %s" % (rm.rel(f), "Исправь и отрендери заново" if bad else "Всё на месте — отдавай человеку")); sys.exit(1 if bad else 0)


if __name__ == "__main__": main(sys.argv[1:])
