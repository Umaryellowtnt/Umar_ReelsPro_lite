#!/usr/bin/env python3
"""new.py — начать ролик: копия композиции человека, речь по словам, планы и пустой план эффектов.

  python3 tools/new.py имя                          открытая композиция
  python3 tools/new.py имя --comp "Ролик 5"         другая композиция
  python3 tools/new.py имя --video голова.mp4       проекта ещё нет, есть только видео
Стиль один, спокойный: styles/calm.md. Цвет акцента на весь ролик: --accent orange.
Дальше можно добавить всё, что понимает words.py: --srt файл.srt, --model large-v3-turbo.
Композицию человека не меняем: работаем в её копии «имя — монтаж».
"""
import json, os, re, sys
import rm, ae, learn, plans, scan, vary, words


def center(v, w, h, dur):
    """горизонтальное видео в вертикальном кадре: где стоит человек. Доля ширины, 0.5 — середина"""
    if not rm.MAC or w * 16 <= h * 9 * 1.05: return 0.5
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        F = []
        for i, m in enumerate(rm.grab(v, [dur * (i + 0.5) / 9 for i in range(9)], 960)): F.append(os.path.join(t, "%d.jpg" % i)); m.convert("RGB").save(F[-1], quality=90)
        X = sorted(b[0] + b[2] / 2 for b in plans.faces(F) if b)
    return X[len(X) // 2] if X else 0.5


def main(a):
    if not a or a[0].startswith("-"): print(__doc__); return
    rm.ready(); name = a[0]; st = "calm"; d = os.path.join(rm.REELS, name)
    if not re.match(r"^[\w\-. а-яА-ЯёЁ]+$", name): rm.die("имя ролика: буквы, цифры, дефис")
    if not learn.done(st): rm.die("стиль ещё не изучен. Сначала посмотри образец и повтори три эффекта: python3 tools/learn.py calm")
    if os.path.exists(os.path.join(d, "reel.json")): rm.die("ролик «%s» уже начат. Дальше: python3 tools/next.py %s" % (name, name))
    src = rm.opt(a, "--comp"); v = rm.opt(a, "--video"); new = name + " — монтаж"
    if v:
        v = os.path.abspath(os.path.expanduser(v)); w, h, fps, dur, snd = rm.probe(v)
        if not w: rm.die("не открывается видео: " + v)
        k = 2160 if min(w, h) >= 2000 else 1080; cx = center(v, w, h, dur)
        src = ae.js("""(function(){ var f = new File(%s), it = null, i, c, l, s, x; for (i = 1; i <= app.project.numItems; i++) if (app.project.item(i) instanceof FootageItem && app.project.item(i).file && app.project.item(i).file.fsName === f.fsName) it = app.project.item(i);
          if (!it) it = app.project.importFile(new ImportOptions(f)); c = app.project.items.addComp(%s, %d, %d, 1, it.duration, it.frameRate || 30); l = c.layers.add(it); s = Math.max(c.width / it.width, c.height / it.height); l.property("ADBE Transform Group").property("ADBE Scale").setValue([s * 100, s * 100]); x = c.width / 2 + (0.5 - %f) * it.width * s; x = Math.max(c.width - it.width * s / 2, Math.min(it.width * s / 2, x)); l.property("ADBE Transform Group").property("ADBE Position").setValue([x, c.height / 2]); c.openInViewer(); return c.name; })();""" % (ae.jstr(v), ae.jstr(name + " — исходник"), k, k * 16 // 9, cx))
        if abs(cx - 0.5) > 0.04: print("видео горизонтальное, человек стоит %s: сдвинул съёмку, чтобы он был в центре кадра" % ("левее" if cx < 0.5 else "правее"))
    s = scan.scan(src); scan.report(s)
    if not [g for g in s["segs"] if g["video"]]: rm.die("в композиции «%s» нет видео. Открой ту, где лежит съёмка" % s["comp"])
    if s["comp"] == new: comp = new
    else:
        comp = ae.js("""(function(){ $.evalFile(new File(%s)); var c = SC.comp(%d), i, n = %s, d; for (i = 1; i <= app.project.numItems; i++) if (app.project.item(i) instanceof CompItem && app.project.item(i).name === n) throw new Error("композиция «" + n + "» уже есть: переименуй её или назови ролик иначе");
          d = c.duplicate(); d.name = n; d.openInViewer(); return d.name; })();""" % (ae.jstr(os.path.join(rm.ROOT, "ae", "scan.jsx")), s["id"], ae.jstr(new)))
    V = vary.start(name); rm.save(os.path.join(d, "scan.json"), s); rm.save(os.path.join(d, "reel.json"), {"name": name, "style": st, "comp": comp, "source": s["comp"], "accent": rm.opt(a, "--accent") or "orange", "entry": True, "cuts": [0, s["dur"]], "scenes": [], "vary": V})
    print("\nРаботаем в копии «%s», исходная «%s» не тронута\n" % (comp, s["comp"]))
    words.main([name] + [x for x in a[1:]])
    R = rm.load(os.path.join(d, "reel.json"))
    if not rm.opt(a, "--accent"): R["accent"] = vary.color(d); rm.save(os.path.join(d, "reel.json"), R); print("\nцвет ролика: %s — лучше других виден на этой съёмке. Человек хочет другой — поменяй accent в reel.json" % R["accent"])
    print("\n" + vary.about(rm.load(os.path.join(d, "reel.json"))))
    print("\nДальше: прочитай styles/%s.md и effects/CATALOG.md, впиши сцены в %s, потом python3 tools/next.py %s" % (st, rm.rel(os.path.join(d, "reel.json")), name))


if __name__ == "__main__": main(sys.argv[1:])
