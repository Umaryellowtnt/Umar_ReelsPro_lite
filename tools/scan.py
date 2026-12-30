#!/usr/bin/env python3
"""scan.py — посмотреть таймлайн человека до работы: что лежит, какие эффекты и шрифты, чем сделаны анимации.

  python3 tools/scan.py                 открытая композиция
  python3 tools/scan.py "Имя композиции" [--sheet кадры.jpg]
Только читает. Подробности пишет в scan.json (в git не попадает).
"""
import json, os, sys
import rm, ae


def scan(name=None):
    return ae.js("(function(){ $.evalFile(new File(%s)); return SC.scan(%s); })();" % (ae.jstr(os.path.join(rm.ROOT, "ae", "scan.jsx")), json.dumps(name)))


def who(a):
    """по имени аниматора понять, чем он сделан"""
    a = a.lower()
    for k, v in (("umarbekscript", "UmarbekScript"), ("reels", "другая панель (Reels)"), ("ac in", "Animation Composer"), ("ac out", "Animation Composer"), ("animator", "руками")):
        if k in a: return v
    return "другой плагин или руками"


def report(s):
    L = s["layers"]; T = [x for x in L if x["type"] == "текст"]; vis = [x for x in L if x["on"]]
    print("Композиция «%s»: %dx%d, %s к/с, %.1f с, слоёв %d" % (s["comp"], s["w"], s["h"], s["fps"], s["dur"], len(L)))
    if abs(s["w"] / s["h"] - 9 / 16) > 0.02: print("! кадр не вертикальный 9:16: эффекты встанут в центральную часть. Спроси человека, тот ли это размер")
    n = {}
    for x in L: n[x["type"]] = n.get(x["type"], 0) + 1
    print("Слои: " + ", ".join("%s %d" % k for k in sorted(n.items(), key=lambda k: -k[1])))
    f = {}
    for x in vis:
        for e in x["fx"]: f[e] = f.get(e, 0) + 1
    print("Эффекты на слоях: " + (", ".join("%s ×%d" % k for k in sorted(f.items(), key=lambda k: -k[1])[:25]) or "нет"))
    if T:
        ft, an, hand = {}, {}, 0
        for x in T:
            ft[x["font"]] = ft.get(x["font"], 0) + 1
            for a in x["anim"]: an[who(a)] = an.get(who(a), 0) + 1
            hand += 1 if x["keys"] and not x["anim"] else 0
        print("Шрифты: " + ", ".join("%s ×%d" % k for k in sorted(ft.items(), key=lambda k: -k[1])[:12]))
        print("Анимации текста: " + (", ".join("%s ×%d" % k for k in an.items()) or "нет") + (", ключами руками ×%d" % hand if hand else ""))
        print("Уже написано: " + " | ".join(x["text"].replace("\r", " ")[:24] for x in T[:14]))
    V = [g for g in s["segs"] if g["video"]]; A = [g for g in s["segs"] if g["audio"]]
    print("Видео, кусков %d: %s" % (len(V), ", ".join(sorted({os.path.basename(g["file"]) for g in V})[:8]) or "нет"))
    print("Звук, кусков %d: %s" % (len(A), ", ".join(sorted({os.path.basename(g["file"]) for g in A})[:8]) or "нет, речь взять неоткуда"))
    miss = sorted({g["file"] for g in s["segs"] if not os.path.exists(g["file"])})
    if miss: print("! потерянные файлы: " + ", ".join(miss[:5]))
    if any(g["remap"] for g in s["segs"]): print("! есть слои с Time Remap: время слов на них может поехать, сверяй на кадрах")
    if s["marks"]: print("Маркеры человека: " + ", ".join("%.2f %s" % tuple(m) for m in s["marks"][:20]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] in ("-h", "--help"): print(__doc__); sys.exit()
    s = scan(a[0] if a and not a[0].startswith("--") else None); rm.save(os.path.join(rm.ROOT, "scan.json"), s); report(s)
    if "--sheet" in a:
        from PIL import Image
        out = rm.opt(a, "--sheet"); t0, t1 = s["work"]; ts = [t0 + (t1 - t0) * (i + 0.5) / 16 for i in range(16)]; tmp = os.path.join(ae.TMP, "scan")
        ims = [Image.open(p).convert("RGB") for p in ae.shots(s["comp"], [(t, os.path.join(tmp, "%02d.png" % i)) for i, t in enumerate(ts)], 3)]; w = 220; h = int(w * ims[0].height / ims[0].width); o = Image.new("RGB", (8 * (w + 4), 2 * (h + 4)))
        for i, m in enumerate(ims): o.paste(rm.label(m.resize((w, h)), "%.1f" % ts[i]), (i % 8 * (w + 4), i // 8 * (h + 4)))
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); o.save(out, quality=85); print("кадры: " + out)
