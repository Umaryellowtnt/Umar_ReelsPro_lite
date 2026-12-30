#!/usr/bin/env python3
"""gallery.py — все эффекты живьём: по композиции на каждый, в открытом проекте, в папке «UR · Галерея».

  python3 tools/gallery.py             собрать галерею и листы сравнения с образцом
  python3 tools/gallery.py rule cta    только эти эффекты
  python3 tools/gallery.py --clear     убрать папку галереи из проекта
  python3 tools/gallery.py --main "Inter Display" --script GreatVibesCyrillic-Regular   как это выглядит с шрифтами-заменами
Это и витрина (открой композицию, посмотри, скопируй слои), и проверка: собралось всё — значит, на этом компьютере система работает.
"""
import json, os, sys
import rm, ae, build


def scene(k, e):
    """сцена-пример эффекта: слова из каталога, время ровно по длине"""
    x = dict(e["example"]); T = e.get("t"); L = max(e["min"] + 0.8, 3.0 if k in ("around", "ladder", "rule", "cta") else 2.6); L = 4.6 if k == "around" else L; n = len(x.get("words") or []); a = 0.0
    x.update(id="g1", fx=k, **{"from": a, "to": a + L}); x["hits"] = [round(0.55 + i * min(0.55, (L - 1.4) / max(1, n)), 2) for i in range(n)]
    if k == "repeat": x.pop("hits")
    if k == "around": x["hits"] = [0.4 + i * 0.12 for i in range(n)]; x["numberHit"] = 0.9
    if x.get("small"): x["smallHits"] = [1.0, 1.7][: len(x["small"])]
    if x.get("tail"): x["tailHits"] = [round(x["hits"][-1] + 0.4 + i * 0.5, 2) for i in range(len(x["tail"]))]
    return x


def main(a):
    if a and a[0] in ("-h", "--help"): print(__doc__); return
    if "--clear" in a:
        print("убрал композиций: %d" % ae.js("""(function(){ var i, it, n = 0; for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof CompItem && /^UR · /.test(it.name) && it.parentFolder && it.parentFolder.name === "UR · Галерея") { it.remove(); n++; } } for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof FolderItem && it.name === "UR · Галерея" && !it.numItems || it instanceof FootageItem && it.name === "UR · null" && !it.usedIn.length) it.remove(); } return n; })();""")); return
    ft = {k: rm.opt(a, "--" + k) for k in ("main", "script") if "--" + k in a}; C = rm.catalog(); only = [x for x in a if not x.startswith("-") and x not in ft.values()]; ft = ft or None; bad = [x for x in only if x not in C]
    if bad: rm.die("нет эффектов: " + ", ".join(bad))
    d = os.path.join(rm.ROOT, "effect-check", "gallery"); done = []; W = "UR · сборка галереи"
    # Собираем в одной рабочей композиции и складываем копии: каждая открытая вкладка тормозит After Effects
    ae.js("""(function(){ var i, it, c, n = %s; for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof CompItem && it.name === n) it.remove(); }
      c = app.project.items.addComp(n, 1080, 1920, 1, 8, 30); c.bgColor = [0.063, 0.102, 0.102]; it = c.layers.addShape(); it.name = "фон (выключи)"; var v = it.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group").property("ADBE Vectors Group"), r = v.addProperty("ADBE Vector Shape - Rect"), q; r.property("ADBE Vector Rect Size").setValue([1080, 1920]); q = v.addProperty("ADBE Vector Graphic - Fill"); q.property("ADBE Vector Fill Color").setValue([0.063, 0.145, 0.145]); it.locked = true; c.openInViewer(); return 1; })();""" % ae.jstr(W))
    for k, e in C.items():
        if only and k not in only: continue
        s = scene(k, e); f = s.get("file")
        if f: s["file"] = os.path.join(rm.ROOT, f)
        if f and not os.path.exists(s["file"]): print("· %s: нужен свой файл, пропускаю" % k); continue
        name = "UR · %s · %s" % (k, e["name"])
        r = ae.js("(function(){ %s return RM.build(%s); })();" % (ae.LIB, json.dumps({"comp": W, "root": rm.ROOT, "dir": rm.ROOT, "clear": True, "fonts": ft, "scenes": build.ready([s], os.path.join(rm.ROOT, "effect-check"))}, ensure_ascii=False)))
        P = [(t, os.path.join(d, "%s_%d.png" % (k, i))) for i, t in enumerate(build.moments(s))]; ae.shots(W, P, plain=True); build.sheet(s, [p for _, p in P], os.path.join(d, k + ".jpg"))
        for _, p in P: os.remove(p)
        ae.js("""(function(){ var i, it, F = null, c = null, z, n = %s; for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof CompItem && it.name === n) it.remove(); else if (it instanceof CompItem && it.name === %s) c = it; else if (it instanceof FolderItem && it.name === "UR · Галерея") F = it; }
          if (!F) F = app.project.items.addFolder("UR · Галерея"); z = c.duplicate(); z.name = n; z.parentFolder = F; z.duration = %.3f; return 1; })();""" % (ae.jstr(name), ae.jstr(W), s["to"]))
        done.append(k); print("✓ %-9s %s%s" % (k, e["name"], "  ! " + "; ".join(r["audit"]) if r["audit"] else ""), flush=True)
    ae.js("""(function(){ var i, it; for (i = app.project.numItems; i >= 1; i--) { it = app.project.item(i); if (it instanceof CompItem && it.name === %s) it.remove(); } return 1; })();""" % ae.jstr(W))
    if os.environ.get("RM_REST"): ae.rest()
    print("\nсобрано %d. Листы «образец сверху, собранное снизу»: %s\nКомпозиции — в проекте, папка «UR · Галерея»" % (len(done), rm.rel(d)))


if __name__ == "__main__": main(sys.argv[1:])
