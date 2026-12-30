#!/usr/bin/env python3
"""effect.py — один эффект с образца в открытую композицию. Для просьб «сделай тут такой же текст, как в ролике».

  python3 tools/effect.py                                                список эффектов и что куда вписывать
  python3 tools/effect.py rule "правило" "экономит" "время" --at 3.2     поставить на 3.2 секунды
Ещё можно: --dur 2.4  --hits 3.4,3.9,4.6 (когда звучит каждое слово)  --comp "Имя"  --y 1200  --file экран.png  --emoji 🔥
           --set accent=orange  --set small=которое,больше  --set look=dim
Убрать: python3 tools/effect.py --clear e1
Кадры рядом с образцом кладёт в effect-check/.
"""
import json, os, sys
import rm, ae, build, plans, resolve


def listing():
    for st, n in (("calm", "СПОКОЙНЫЙ СТИЛЬ"), ("modern", "ДОПОЛНИТЕЛЬНЫЕ"), ("any", "ВСТАВКИ")):
        print("\n" + n)
        for k, e in rm.catalog().items():
            if e["style"] == st: print("  %-9s %-22s %s\n%s%s" % (k, e["name"], e["when"], " " * 13, " | ".join("%s ≤%d%s" % (s["name"], s["max"], " (можно без)" if s.get("opt") else "") for s in e["slots"][:4]) + (" …" if len(e["slots"]) > 4 else "")))


def main(a):
    if not a: print(__doc__); listing(); return
    if a[0] in ("-h", "--help"): print(__doc__); return
    comp = rm.opt(a, "--comp") or ae.js("(function(){ var c = app.project.activeItem; if (!(c instanceof CompItem)) throw new Error('открой композицию, в которую ставить'); return c.name; })();")
    if a[0] == "--clear":
        n = ae.js("(function(){ %s RM.init(%s, {}); return RM.clear(%s); })();" % (ae.LIB, ae.jstr(comp), ae.jstr(a[1]))); print("убрал слоёв: %d" % n); return
    rm.ready(); fx = a[0]; C = rm.catalog(); c = C.get(fx) or rm.die("нет эффекта «%s». Список: python3 tools/effect.py" % fx); words = []
    for x in a[1:]:
        if x.startswith("--"): break
        words.append(x)
    at = float(rm.opt(a, "--at", 0)); dur = float(rm.opt(a, "--dur", max(2.4, c["min"]))); h = rm.opt(a, "--hits")
    for w, s in zip(words, c["slots"]):
        if len(w) > s["max"]: rm.die("«%s» — %d букв, а в «%s» влезает %d. Скажи короче" % (w, len(w), s["name"], s["max"]))
    need = len([s for s in c["slots"] if not s.get("opt")])
    if len(words) < need: rm.die("нужно мест: %d — %s" % (need, ", ".join(s["name"] for s in c["slots"][:need])))
    if dur < c["min"] - 0.05: rm.die("этому эффекту нужно от %.1f с" % c["min"])
    s = {"fx": fx, "from": at, "to": at + dur, "words": words}
    if h: s["hits"] = [float(x) for x in h.split(",")]
    if rm.opt(a, "--emoji"): s["emoji"] = rm.opt(a, "--emoji")
    for k in ("x", "y", "file", "start", "focus"):
        v = rm.opt(a, "--" + k)
        if v is not None: s[k] = os.path.abspath(os.path.expanduser(v)) if k == "file" else float(v)
    for i, x in enumerate(a):
        if x == "--set" and i + 1 < len(a):
            k, _, v = a[i + 1].partition("="); s[k] = v.split(",") if k in ("small", "tail", "icons") else ({"true": True, "false": False}.get(v, float(v) if v.replace(".", "", 1).isdigit() and k in ("value", "bars", "big", "pair", "gap", "size", "bold", "mark") else v))
    if s.get("tail"): n = len(s["tail"]); z = (s.get("hits") or [at + dur * 0.5])[-1] + 0.45; s["tailHits"] = [round(z + i * max(0.35, (at + dur - z) / n), 2) for i in range(n)]
    d = os.path.join(rm.ROOT, "effect-check"); s = build.ready([s], d)[0]; ae.alive(); own = not resolve.full(s) and fx not in ("around", "bubble", "insert"); face, C = None, []
    if own:                                                                           # где лицо и светло ли под словами: на съёмке, до того как встанет эффект
        face, C = plans.glance(comp, [at + dur * q for q in (0.2, 0.5, 0.8)], d)
        if face and fx != "subs": s["face"] = face
    r = ae.js("""(function(){ %s var p = { comp: %s, root: %s, dir: %s, scenes: [%s] }, c = RM.find(p.comp), used = {}, i, n = 1; for (i = 1; i <= c.numLayers; i++) if (/^RM\\|/.test(c.layer(i).comment)) used[c.layer(i).comment.substr(3)] = 1;
      while (used["e" + n]) n++; p.scenes[0].id = "e" + n; i = RM.build(p); i.id = "e" + n; return i; })();""" % (ae.LIB, ae.jstr(comp), ae.jstr(rm.ROOT), ae.jstr(rm.ROOT), json.dumps(s, ensure_ascii=False)))
    s["id"] = r["id"]; s.setdefault("hits", [at + 0.1 + i * dur * 0.7 / max(1, len(words)) for i in range(len(words))])
    q = r["scenes"][0]; A, mv = q.get("area"), q.get("moved") or 0; P = [(t, os.path.join(d, "tmp_%d.png" % i)) for i, t in enumerate(build.moments(s))]; ae.shots(comp, P)
    out = build.sheet(s, [p for _, p in P], os.path.join(d, "%s_%s.jpg" % (s["id"], fx)), None, mv, A)
    if mv: print("· сдвинул на %+d, чтобы не закрывать лицо" % mv)
    if face and A and A[1] < face[1] + face[3] - 12 and A[3] > face[1] + 12 and A[0] < face[0] + face[2] - 12 and A[2] > face[0] + 12: print("! слова лежат на лице: подбородок на %d, верх слов на %d. Возьми слова короче или другую секунду, где лицо выше%s" % (face[1] + face[3], A[1], ", либо подвинь через --y" if fx in build.BASE else ""))
    v = plans.lum(C[1], A) if own and A and fx not in build.PLATES and s.get("look") != "dim" else None
    if v and v > 125: print("! под словами светлая съёмка (%d из 255), белые буквы потеряются: добавь --set look=dim" % v)
    for p in [p for _, p in P] + C: os.remove(p)
    for x in r["audit"]: print("! " + x)
    print("стоит в «%s» как %s, %.2f–%.2f с. Сравни с образцом: %s\nНе то — убери (--clear %s) и поставь с другими словами или временем" % (comp, s["id"], at, at + dur, rm.rel(out), s["id"]))


if __name__ == "__main__": main(sys.argv[1:])
